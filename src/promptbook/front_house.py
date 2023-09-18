"""Front of house: ushers, incidents, lost property, merchandise.

Merchandise sales draw stock down in the same transaction
that records the sale, and a sale that would take stock
below zero is refused rather than clamped.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

USHER_ROLES = ("usher", "door", "box_office", "cloakroom", "lead")
SHIFT_STATUSES = ("scheduled", "confirmed", "worked", "no_show", "cancelled")
SHIFT_TRANSITIONS = {
    "scheduled": ("confirmed", "cancelled"),
    "confirmed": ("worked", "no_show", "cancelled"),
    "worked": (),
    "no_show": (),
    "cancelled": (),
}


@dataclass(frozen=True)
class UsherShift(TimestampedRecord):
    performance_id: int
    person_id: int
    role: str
    starts_at: str
    ends_at: str
    status: str
    notes: str


_SHIFTS = Family("usher_shifts", UsherShift, "usher_shift")
_SHIFT_SPECS: dict[str, FieldSpec] = {
    "role": ("choice", USHER_ROLES),
    "notes": ("optional_text", 500),
}
get_shift = _SHIFTS.get
update_shift = _SHIFTS.updater(_SHIFT_SPECS)
list_shifts = _SHIFTS.child_lister(
    get_performance, "performance_id", "starts_at", status_choices=SHIFT_STATUSES
)
set_shift_status = status_setter(
    "usher_shifts", "usher_shift", get_shift, SHIFT_STATUSES, SHIFT_TRANSITIONS
)
