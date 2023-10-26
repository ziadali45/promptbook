"""Technical and stage management.

Cue numbers are unique per kind within a production, so
LX 12 and SQ 12 coexist while a second LX 12 is refused.
Equipment that fails a safety check leaves service until
a later check passes it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

SET_STATUSES = ("planned", "building", "ready", "in_use", "stored", "struck")
SET_TRANSITIONS = {
    "planned": ("building", "struck"),
    "building": ("ready", "struck"),
    "ready": ("in_use", "stored"),
    "in_use": ("stored", "struck"),
    "stored": ("in_use", "struck"),
    "struck": (),
}


@dataclass(frozen=True)
class SetPiece(TimestampedRecord):
    production_id: int
    code: str
    name: str
    status: str
    location: str
    notes: str


_SET_PIECES = Family("set_pieces", SetPiece, "set_piece")
_SET_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "location": ("optional_text", 160),
    "notes": ("optional_text", 500),
}
get_set_piece = _SET_PIECES.get
update_set_piece = _SET_PIECES.updater(
    _SET_SPECS,
    unique_field="code",
    unique_scope=lambda piece: {"production_id": piece.production_id},
)
list_set_pieces = _SET_PIECES.child_lister(
    get_production, "production_id", "code", status_choices=SET_STATUSES
)
set_set_piece_status = status_setter(
    "set_pieces", "set_piece", get_set_piece, SET_STATUSES, SET_TRANSITIONS
)


def create_set_piece(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> SetPiece:
    get_production(conn, production_id)
    cleaned = clean_fields(values, _SET_SPECS, partial=False)
    require_present(cleaned, "set_piece", "code", "name")
    row = {**cleaned, "production_id": production_id, "status": "planned"}
    return _SET_PIECES.create(
        conn,
        row,
        actor,
        now,
        unique_field="code",
        unique_scope={"production_id": production_id},
    )


CUE_KINDS = ("LX", "SQ", "FLY", "PYRO", "AV", "SM")
CUE_STATUSES = ("draft", "plotted", "checked", "cut")
CUE_TRANSITIONS = {
    "draft": ("plotted", "cut"),
    "plotted": ("checked", "draft", "cut"),
    "checked": ("plotted", "cut"),
    "cut": ("draft",),
}


@dataclass(frozen=True)
class Cue(TimestampedRecord):
    production_id: int
    kind: str
    number: str
    description: str
    standby_at: str
    status: str
    notes: str


_CUES = Family("cues", Cue, "cue")
_CUE_SPECS: dict[str, FieldSpec] = {
    "kind": ("choice", CUE_KINDS),
    "number": ("text", 16),
    "description": ("optional_text", 500),
    "standby_at": ("optional_text", 40),
    "notes": ("optional_text", 500),
}
get_cue = _CUES.get
update_cue = _CUES.updater(_CUE_SPECS)
list_cues = _CUES.child_lister(
    get_production, "production_id", "number", status_choices=CUE_STATUSES
)
set_cue_status = status_setter("cues", "cue", get_cue, CUE_STATUSES, CUE_TRANSITIONS)


def create_cue(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> Cue:
    get_production(conn, production_id)
    cleaned = clean_fields(values, _CUE_SPECS, partial=False)
    require_present(cleaned, "cue", "kind", "number")
    clash = conn.execute(
        "SELECT id FROM cues WHERE production_id = ? AND kind = ?"
        " AND number = ? AND status != 'cut'",
        (production_id, cleaned["kind"], cleaned["number"]),
    ).fetchone()
    if clash is not None:
        raise conflict("cue_exists", "that cue number already exists for the kind")
    row = {**cleaned, "production_id": production_id, "status": "draft"}
    return _CUES.create(conn, row, actor, now)


def cue_sheet(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Live cues in kind and number order for the prompt copy."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT id AS cue_id, kind, number, description,
               standby_at, status
        FROM cues
        WHERE production_id = ? AND status != 'cut'
        ORDER BY kind, CAST(number AS REAL), number
        """,
        (production_id,),
    )


REPORT_STATUSES = ("draft", "filed")
REPORT_TRANSITIONS = {"draft": ("filed",), "filed": ()}


@dataclass(frozen=True)
class ShowReport(TimestampedRecord):
    performance_id: int
    reported_by: str
    house_count: int
    started_at: str
    ended_at: str
    status: str
    notes: str


_REPORTS = Family("show_reports", ShowReport, "show_report")
_REPORT_SPECS: dict[str, FieldSpec] = {
    "reported_by": ("text", 120),
    "house_count": ("int", (0, 100000, False)),
    "notes": ("optional_text", 2000),
}
get_show_report = _REPORTS.get
update_show_report = _REPORTS.updater(_REPORT_SPECS)
list_show_reports = _REPORTS.child_lister(
    get_performance, "performance_id", "id", status_choices=REPORT_STATUSES
)
set_show_report_status = status_setter(
    "show_reports",
    "show_report",
    get_show_report,
    REPORT_STATUSES,
    REPORT_TRANSITIONS,
)


def create_show_report(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    started_at: str | None = None,
    ended_at: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> ShowReport:
    performance = get_performance(conn, performance_id)
    cleaned = clean_fields(values, _REPORT_SPECS, partial=False)
    require_present(cleaned, "show_report", "reported_by")
    house = cleaned.get("house_count") or 0
    if house > performance.capacity:
        raise conflict("house_over_capacity", "house count exceeds venue capacity")
    start = parse_time("started_at", started_at) if started_at else ""
    end = parse_time("ended_at", ended_at) if ended_at else ""
    if start and end and end <= start:
        raise conflict("show_times_inverted", "ended_at must follow started_at")
    row = {
        **cleaned,
        "performance_id": performance_id,
        "house_count": house,
        "started_at": start,
        "ended_at": end,
        "status": "draft",
    }
    return _REPORTS.create(conn, row, actor, now)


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


@dataclass(frozen=True)
class Consumable(TimestampedRecord):
    code: str
    name: str
    stock: int
    reorder_level: int
    active: int
    notes: str


_CONSUMABLES = Family("consumables", Consumable, "consumable")
_CONSUMABLE_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "stock": ("int", (0, 1000000, False)),
    "reorder_level": ("int", (0, 1000000, False)),
    "notes": ("optional_text", 500),
}
create_consumable = _CONSUMABLES.creator(
    _CONSUMABLE_SPECS,
    "code",
    "name",
    defaults={"stock": 0, "reorder_level": 0},
    unique_field="code",
)
get_consumable = _CONSUMABLES.get
list_consumables = _CONSUMABLES.lister("code")
update_consumable = _CONSUMABLES.updater(_CONSUMABLE_SPECS, unique_field="code")
set_consumable_active = _CONSUMABLES.active


def low_stock(conn: Conn) -> list[dict[str, Any]]:
    """Active consumables at or below reorder level."""
    return query_dicts(
        conn,
        """
        SELECT id AS consumable_id, code, name, stock, reorder_level
        FROM consumables
        WHERE active = 1 AND stock <= reorder_level
        ORDER BY stock, code
        """,
        (),
    )


def adjust_stock(
    conn: Conn,
    consumable_id: int,
    *,
    actor: str,
    delta: int,
    now: Stamp = None,
) -> Consumable:
    """Move stock by a signed delta, never below zero."""
    item = get_consumable(conn, consumable_id)
    if not item.active:
        raise conflict("consumable_inactive", "inactive consumable stock is frozen")
    if delta == 0:
        raise conflict("stock_delta_zero", "a stock adjustment moves something")
    if item.stock + delta < 0:
        raise conflict("stock_negative", "stock cannot go below zero")
    with mutation(conn, actor, now) as (_actor, stamp):
        update_row(
            conn,
            "consumables",
            consumable_id,
            {"stock": item.stock + delta, "updated_at": stamp},
        )
    return get_consumable(conn, consumable_id)


RISK_STATUSES = ("draft", "approved", "superseded")
RISK_TRANSITIONS = {
    "draft": ("approved",),
    "approved": ("superseded",),
    "superseded": (),
}


@dataclass(frozen=True)
class RiskAssessment(TimestampedRecord):
    production_id: int | None
    activity: str
    hazard: str
    likelihood: int
    impact: int
    controls: str
    status: str
    assessed_on: str
    notes: str


_RISKS = Family("risk_assessments", RiskAssessment, "risk_assessment")
_RISK_SPECS: dict[str, FieldSpec] = {
    "activity": ("text", 200),
    "hazard": ("text", 500),
    "likelihood": ("int", (1, 5, False)),
    "impact": ("int", (1, 5, False)),
    "controls": ("optional_text", 1000),
    "notes": ("optional_text", 500),
}
get_risk_assessment = _RISKS.get
update_risk_assessment = _RISKS.updater(_RISK_SPECS)
list_risk_assessments = _RISKS.lister(
    "assessed_on", choices={"status": RISK_STATUSES}, active=False
)


def _risk_guard(conn: Conn, item: RiskAssessment, target: str, extra: dict[str, Any]) -> None:
    if target == "approved" and not item.controls.strip():
        raise conflict("risk_controls_required", "approval needs recorded controls")


set_risk_assessment_status = status_setter(
    "risk_assessments",
    "risk_assessment",
    get_risk_assessment,
    RISK_STATUSES,
    RISK_TRANSITIONS,
    guard=_risk_guard,
)


def create_risk_assessment(
    conn: Conn,
    *,
    actor: str,
    assessed_on: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> RiskAssessment:
    if production_id is not None:
        get_production(conn, production_id)
    cleaned = clean_fields(values, _RISK_SPECS, partial=False)
    require_present(cleaned, "risk_assessment", "activity", "hazard")
    row = {
        **cleaned,
        "production_id": production_id,
        "assessed_on": parse_date("assessed_on", assessed_on).isoformat(),
        "status": "draft",
    }
    return _RISKS.create(conn, row, actor, now)


def high_risks(conn: Conn) -> list[dict[str, Any]]:
    """Approved assessments scoring twelve or more."""
    return query_dicts(
        conn,
        """
        SELECT id AS risk_assessment_id, production_id, activity,
               hazard, likelihood, impact,
               likelihood * impact AS score, assessed_on
        FROM risk_assessments
        WHERE status = 'approved' AND likelihood * impact >= 12
        ORDER BY score DESC, activity
        """,
        (),
    )
