"""Props: physical items a production needs on stage."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.inventory import (
    ASSIGNMENT_STATUSES,
    ASSIGNMENT_TRANSITIONS,
    CONDITIONS,
    base_specs,
    check_available,
    committed_quantity,
)
from promptbook.productions import get_production
from promptbook.reporting import grouped_count
from promptbook.store import Conn, Stamp, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.transitions import apply_status, check_transition
from promptbook.validation import FieldSpec, clean_fields

CATEGORIES = (
    "general",
    "furniture",
    "hand_prop",
    "weapon",
    "food",
    "paper",
    "electronic",
    "other",
)


@dataclass(frozen=True)
class Prop(TimestampedRecord):
    code: str
    name: str
    category: str
    quantity: int
    condition: str
    location: str
    owner: str
    replacement_cost_cents: int | None
    notes: str
    active: int


_PROPS = Family("props", Prop, "prop")
_SPECS: dict[str, FieldSpec] = {
    **base_specs("replacement_cost_cents"),
    "category": ("choice", CATEGORIES),
    "quantity": ("int", (0, 100000, False)),
    "owner": ("optional_text", 120),
}

create_prop = _PROPS.creator(
    _SPECS,
    "code",
    "name",
    defaults={"category": "general", "quantity": 1, "condition": "good"},
    unique_field="code",
)
get_prop = _PROPS.get
list_props = _PROPS.lister("code", "condition", CONDITIONS)
update_prop = _PROPS.updater(_SPECS, unique_field="code")
set_prop_active = _PROPS.active


@dataclass(frozen=True)
class PropAssignment(TimestampedRecord):
    prop_id: int
    production_id: int
    scene: str
    quantity: int
    status: str
    needed_on: str | None
    returned_on: str | None
    notes: str


_ASSIGNMENTS = Family("prop_assignments", PropAssignment, "prop_assignment")
_ASSIGNMENT_SPECS: dict[str, FieldSpec] = {
    "scene": ("optional_text", 120),
    "quantity": ("int", (1, 100000, False)),
    "notes": ("optional_text", 500),
}

get_assignment = _ASSIGNMENTS.get
list_assignments = _ASSIGNMENTS.child_lister(
    get_production, "production_id", "id", status_choices=ASSIGNMENT_STATUSES
)


def assign_prop(
    conn: Conn,
    prop_id: int,
    production_id: int,
    *,
    actor: str,
    needed_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> PropAssignment:
    prop = get_prop(conn, prop_id)
    get_production(conn, production_id)
    if not prop.active or prop.condition in ("lost", "retired"):
        raise conflict("prop_unavailable", "prop is not available to assign")
    cleaned = clean_fields(values, _ASSIGNMENT_SPECS, partial=False)
    quantity = cleaned.get("quantity") or 1
    committed = committed_quantity(conn, "prop_assignments", "prop_id", prop_id)
    check_available("prop", prop.quantity, committed, quantity)
    row = {
        **cleaned,
        "prop_id": prop_id,
        "production_id": production_id,
        "quantity": quantity,
        "status": "reserved",
        "needed_on": parse_date("needed_on", needed_on).isoformat()
        if needed_on
        else None,
        "returned_on": None,
    }
    return _ASSIGNMENTS.create(conn, row, actor, now)


def set_assignment_status(
    conn: Conn,
    assignment_id: int,
    *,
    actor: str,
    status: str,
    returned_on: str | None = None,
    now: Stamp = None,
) -> PropAssignment:
    assignment = get_assignment(conn, assignment_id)
    check_transition(
        "prop_assignment",
        assignment.status,
        status,
        ASSIGNMENT_STATUSES,
        ASSIGNMENT_TRANSITIONS,
    )
    apply_status(
        conn,
        "prop_assignments",
        "prop_assignment",
        assignment_id,
        status,
        actor=actor,
        now=now,
    )
    if status in ("returned", "lost", "damaged") and returned_on:
        update_row(
            conn,
            "prop_assignments",
            assignment_id,
            {"returned_on": parse_date("returned_on", returned_on).isoformat()},
        )
    return get_assignment(conn, assignment_id)


def prop_readiness(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT a.id AS assignment_id, p.code AS prop_code,
               p.name AS prop_name, a.scene, a.quantity,
               a.status, a.needed_on, p.condition, p.location
        FROM prop_assignments a
        JOIN props p ON p.id = a.prop_id
        WHERE a.production_id = ?
        ORDER BY a.needed_on, p.code
        """,
        (production_id,),
    )


def condition_summary(conn: Conn) -> list[dict[str, Any]]:
    return grouped_count(conn, "props", "condition", "props")
