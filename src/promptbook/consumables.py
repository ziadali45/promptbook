"""Consumables stock and risk assessments.

Stock adjustments refuse to drive a count negative, and
high residual risks surface for production meetings;
split from technical stage management.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present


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
