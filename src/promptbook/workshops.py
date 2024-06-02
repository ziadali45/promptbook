"""Education workshops and enrolments.

Enrolments draw places against workshop capacity in the
same transaction that records them. A full or cancelled
workshop refuses new enrolments rather than overbooking.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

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
