"""Education workshops and enrolments.

Enrolments draw places against workshop capacity in the
same transaction that records them. A full or cancelled
workshop refuses new enrolments rather than overbooking.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

WORKSHOP_STATUSES = ("scheduled", "open", "full", "completed", "cancelled")
WORKSHOP_TRANSITIONS = {
    "scheduled": ("open", "cancelled"),
    "open": ("full", "completed", "cancelled"),
    "full": ("open", "completed", "cancelled"),
    "completed": (),
    "cancelled": ("scheduled",),
}
_FEE_MONEY = ("money_cents", (0, 10_000_000, False))


@dataclass(frozen=True)
class Workshop(TimestampedRecord):
    code: str
    title: str
    facilitator: str
    production_id: int | None
    session_on: str
    starts_at: str
    ends_at: str
    capacity: int
    fee_cents: int
    status: str
    notes: str


_WORKSHOPS = Family("workshops", Workshop, "workshop")
_WORKSHOP_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "title": ("text", 200),
    "facilitator": ("optional_text", 160),
    "capacity": ("int", (1, 1000, False)),
    "fee_cents": _FEE_MONEY,
    "notes": ("optional_text", 500),
}
get_workshop = _WORKSHOPS.get
update_workshop = _WORKSHOPS.updater(_WORKSHOP_SPECS, unique_field="code")
list_workshops = _WORKSHOPS.lister("session_on", {"status": WORKSHOP_STATUSES}, active=False)


def create_workshop(
    conn: Conn,
    *,
    actor: str,
    session_on: str,
    starts_at: str,
    ends_at: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Workshop:
    """Schedule a workshop; the session window runs forwards."""
    if production_id is not None:
        get_production(conn, production_id)
    cleaned = clean_fields(values, _WORKSHOP_SPECS, partial=False)
    require_present(cleaned, "workshop", "code", "title")
    start = parse_time("starts_at", starts_at)
    finish = parse_time("ends_at", ends_at)
    if finish <= start:
        raise conflict("workshop_window_invalid", "workshop must end after it starts")
    row = {
        **cleaned,
        "production_id": production_id,
        "session_on": parse_date("session_on", session_on).isoformat(),
        "starts_at": start,
        "ends_at": finish,
        "capacity": cleaned.get("capacity") or 20,
        "fee_cents": cleaned.get("fee_cents") or 0,
        "status": "scheduled",
    }
    return _WORKSHOPS.create(conn, row, actor, now, unique_field="code")


set_workshop_status = status_setter(
    "workshops", "workshop", get_workshop, WORKSHOP_STATUSES, WORKSHOP_TRANSITIONS
)
