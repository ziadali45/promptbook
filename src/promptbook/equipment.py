"""Equipment register and safety checks.

Equipment that fails a safety check leaves service until
a later check passes it; split from technical stage
management so each module stays reviewable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.validation import FieldSpec, clean_fields, require_present

EQUIPMENT_CATEGORIES = (
    "lighting",
    "sound",
    "rigging",
    "pyro",
    "av",
    "tools",
    "other",
)
EQUIPMENT_CONDITIONS = ("good", "worn", "faulty", "out_of_service")


@dataclass(frozen=True)
class Equipment(TimestampedRecord):
    code: str
    name: str
    category: str
    condition: str
    location: str
    active: int
    notes: str


_EQUIPMENT = Family("equipment", Equipment, "equipment")
_EQUIPMENT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "category": ("choice", EQUIPMENT_CATEGORIES),
    "condition": ("choice", EQUIPMENT_CONDITIONS),
    "location": ("optional_text", 160),
    "notes": ("optional_text", 500),
}
create_equipment = _EQUIPMENT.creator(
    _EQUIPMENT_SPECS,
    "code",
    "name",
    defaults={"category": "other", "condition": "good"},
    unique_field="code",
)
get_equipment = _EQUIPMENT.get
list_equipment = _EQUIPMENT.lister("code")
update_equipment = _EQUIPMENT.updater(_EQUIPMENT_SPECS, unique_field="code")
set_equipment_active = _EQUIPMENT.active


CHECK_RESULTS = ("pass", "fail", "advisory")


@dataclass(frozen=True)
class SafetyCheck(TimestampedRecord):
    equipment_id: int
    checked_on: str
    result: str
    next_due_on: str | None
    checked_by: str
    notes: str


_CHECKS = Family("safety_checks", SafetyCheck, "safety_check")
_CHECK_SPECS: dict[str, FieldSpec] = {
    "result": ("choice", CHECK_RESULTS),
    "checked_by": ("optional_text", 120),
    "notes": ("optional_text", 500),
}
get_safety_check = _CHECKS.get
update_safety_check = _CHECKS.updater(_CHECK_SPECS)
list_safety_checks = _CHECKS.child_lister(get_equipment, "equipment_id", "checked_on")


def record_safety_check(
    conn: Conn,
    equipment_id: int,
    *,
    actor: str,
    checked_on: str,
    next_due_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> SafetyCheck:
    item = get_equipment(conn, equipment_id)
    if not item.active:
        raise conflict("equipment_inactive", "inactive equipment is not checked")
    cleaned = clean_fields(values, _CHECK_SPECS, partial=False)
    require_present(cleaned, "safety_check", "result")
    checked = parse_date("checked_on", checked_on)
    due = parse_date("next_due_on", next_due_on) if next_due_on else None
    if due is not None and due <= checked:
        raise conflict("check_due_inverted", "next_due_on must follow checked_on")
    row = {
        **cleaned,
        "equipment_id": equipment_id,
        "checked_on": checked.isoformat(),
        "next_due_on": due.isoformat() if due else None,
    }
    with mutation(conn, actor, now) as (_actor, stamp):
        check = _CHECKS.create(conn, row, actor, now)
        if cleaned["result"] == "fail":
            update_row(
                conn,
                "equipment",
                equipment_id,
                {"condition": "out_of_service", "updated_at": stamp},
            )
        elif cleaned["result"] == "pass" and item.condition == "out_of_service":
            update_row(
                conn,
                "equipment",
                equipment_id,
                {"condition": "good", "updated_at": stamp},
            )
    return check


def overdue_checks(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Active equipment whose latest check is past due."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT e.id AS equipment_id, e.code, e.name, e.condition,
               c.checked_on, c.result, c.next_due_on,
               CAST(julianday(?) - julianday(c.next_due_on) AS INTEGER)
                   AS days_overdue
        FROM equipment e
        JOIN safety_checks c ON c.equipment_id = e.id
        WHERE e.active = 1 AND c.next_due_on IS NOT NULL
          AND c.next_due_on < ?
          AND c.id = (
              SELECT MAX(id) FROM safety_checks
              WHERE equipment_id = e.id
          )
        ORDER BY c.next_due_on, e.code
        """,
        (day, day),
    )
