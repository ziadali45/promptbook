"""Rehearsal calls: who is called, and whether they came.

A call binds one person to one rehearsal, optionally in a
role. The same person cannot be called twice to one
rehearsal, nor to two rehearsals whose times overlap on
the same day, because a company cannot rehearse a person
in two rooms at once.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.rehearsals import get_rehearsal
from promptbook.validation import FieldSpec

STATUSES = ("called", "confirmed", "attended", "late", "absent", "excused")
TRANSITIONS = {
    "called": ("confirmed", "attended", "late", "absent", "excused"),
    "confirmed": ("attended", "late", "absent", "excused"),
    "attended": (),
    "late": (),
    "absent": ("excused",),
    "excused": (),
}


@dataclass(frozen=True)
class RehearsalCall(TimestampedRecord):
    rehearsal_id: int
    person_id: int
    role_id: int | None
    call_time: str | None
    status: str
    arrived_at: str | None
    absence_reason: str
    notes: str


_CALLS = Family("rehearsal_calls", RehearsalCall, "rehearsal_call")
_SPECS: dict[str, FieldSpec] = {
    "absence_reason": ("optional_text", 300),
    "notes": ("optional_text", 500),
}

get_call = _CALLS.get
list_calls = _CALLS.child_lister(
    get_rehearsal, "rehearsal_id", "call_time", status_choices=STATUSES
)
