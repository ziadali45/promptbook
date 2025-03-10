"""Wig stock and wig fittings for productions.

A fitting only completes while the wig is available to
wear, and retiring a wig with open fittings is refused.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

WIG_STATUSES = ("in_stock", "in_use", "cleaning", "repair", "retired")
WIG_TRANSITIONS = {
    "in_stock": ("in_use", "cleaning", "repair", "retired"),
    "in_use": ("in_stock", "cleaning", "repair"),
    "cleaning": ("in_stock", "repair"),
    "repair": ("in_stock", "retired"),
    "retired": ("in_stock",),
}


@dataclass(frozen=True)
class Wig(TimestampedRecord):
    code: str
    name: str
    style: str
    colour: str
    length_cm: int
    maker: str
    location: str
    production_id: int | None
    acquired_on: str | None
    cost_cents: int
    status: str
    notes: str

    @property
    def wearable(self) -> bool:
        return self.status in ("in_stock", "in_use")


_WIGS = Family("wig_stock", Wig, "wig")
_WIG_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 200),
    "style": ("optional_text", 120),
    "colour": ("optional_text", 80),
    "length_cm": ("int", (0, 300, False)),
    "maker": ("optional_text", 160),
    "location": ("optional_text", 160),
    "cost_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_wig = _WIGS.get
update_wig = _WIGS.updater(_WIG_SPECS, unique_field="code")
list_wigs = _WIGS.lister("code", {"status": WIG_STATUSES}, active=False)

add_wig = _WIGS.creator(
    _WIG_SPECS,
    "code",
    "name",
    defaults={"length_cm": 0, "cost_cents": 0, "status": "in_stock"},
    active=False,
    dates=("acquired_on",),
    refs=(("production_id", get_production),),
    unique_field="code",
)


def _wig_guard(conn: Conn, wig: Wig, target: str, extra: dict[str, Any]) -> None:
    if target == "retired":
        open_fittings = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS open_fittings FROM wig_fittings
            WHERE wig_id = ? AND status = 'scheduled'
            """,
            (wig.id,),
        )
        if int(open_fittings[0]["open_fittings"]):
            raise conflict("wig_has_open_fittings", "settle scheduled fittings first")
    if target == "in_use" and wig.production_id is None:
        raise conflict("wig_unassigned", "assign the wig to a production before use")


set_wig_status = status_setter(
    "wig_stock",
    "wig",
    get_wig,
    WIG_STATUSES,
    WIG_TRANSITIONS,
    guard=_wig_guard,
)


FITTING_STATUSES = ("scheduled", "fitted", "adjusted", "cancelled")
FITTING_TRANSITIONS = {
    "scheduled": ("fitted", "cancelled"),
    "fitted": ("adjusted", "scheduled"),
    "adjusted": ("fitted",),
    "cancelled": ("scheduled",),
}


@dataclass(frozen=True)
class WigFitting(TimestampedRecord):
    wig_id: int
    person_id: int
    production_id: int | None
    fitting_on: str
    head_circumference_mm: int
    fee_cents: int
    status: str
    alteration_notes: str
    notes: str

    @property
    def open_fitting(self) -> bool:
        return self.status == "scheduled"


_FITTINGS = Family("wig_fittings", WigFitting, "wig_fitting")
_FITTING_SPECS: dict[str, FieldSpec] = {
    "head_circumference_mm": ("int", (0, 900, False)),
    "fee_cents": ("money_cents", (0, 10_000_000_000, False)),
    "alteration_notes": ("optional_text", 500),
    "notes": ("optional_text", 500),
}
get_fitting = _FITTINGS.get
update_fitting = _FITTINGS.updater(_FITTING_SPECS)
list_fittings = _FITTINGS.child_lister(get_wig, "wig_id", "fitting_on", FITTING_STATUSES)


def _fitting_parent_guard(wig: Wig) -> None:
    if wig.status == "retired":
        raise conflict("wig_retired", "a retired wig takes no fittings")


schedule_fitting = _FITTINGS.child_creator(
    get_wig,
    "wig_id",
    _FITTING_SPECS,
    defaults={"head_circumference_mm": 0, "fee_cents": 0, "status": "scheduled"},
    dates=("fitting_on",),
    required_dates=("fitting_on",),
    refs=(("person_id", get_person), ("production_id", get_production)),
    required_refs=("person_id",),
    parent_guard=_fitting_parent_guard,
)


def _fitting_guard(conn: Conn, fitting: WigFitting, target: str, extra: dict[str, Any]) -> None:
    if target in ("fitted", "adjusted"):
        booked_wig = get_wig(conn, fitting.wig_id)
        if not booked_wig.wearable:
            raise conflict("wig_not_wearable", "wig must be in stock or in use")


set_fitting_status = status_setter(
    "wig_fittings",
    "wig_fitting",
    get_fitting,
    FITTING_STATUSES,
    FITTING_TRANSITIONS,
    guard=_fitting_guard,
)


def wig_stock_by_style(conn: Conn) -> list[dict[str, Any]]:
    """Wig counts and replacement value grouped by style."""
    return query_dicts(
        conn,
        """
        SELECT COALESCE(NULLIF(style, ''), 'unstyled') AS style,
               COUNT(*) AS wigs,
               SUM(status = 'in_stock') AS in_stock,
               SUM(status = 'in_use') AS in_use,
               SUM(status IN ('cleaning', 'repair')) AS unavailable,
               SUM(cost_cents) AS cost_cents
        FROM wig_stock
        WHERE status != 'retired'
        GROUP BY style
        ORDER BY wigs DESC, style
        """,
    )


def fittings_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Scheduled and completed wig fittings per production."""
    return query_dicts(
        conn,
        """
        SELECT COALESCE(p.code, 'unassigned') AS production_code,
               COUNT(f.id) AS fittings,
               SUM(f.status = 'scheduled') AS scheduled,
               SUM(f.status IN ('fitted', 'adjusted')) AS completed,
               SUM(f.fee_cents) AS fee_cents,
               MIN(CASE WHEN f.status = 'scheduled'
                        THEN f.fitting_on END) AS next_fitting_on
        FROM wig_fittings f
        LEFT JOIN productions p ON p.id = f.production_id
        WHERE f.status != 'cancelled'
        GROUP BY p.code
        ORDER BY scheduled DESC, production_code
        """,
    )
