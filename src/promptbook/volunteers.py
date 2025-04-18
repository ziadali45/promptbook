"""Volunteers and their shifts.

A volunteer applies, becomes active, and takes shifts.
Only an active volunteer can be scheduled, and a worked
shift must record its minutes so contributed time is
measured rather than guessed.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

VOLUNTEER_STATUSES = ("applied", "active", "inactive")
VOLUNTEER_TRANSITIONS = {
    "applied": ("active", "inactive"),
    "active": ("inactive",),
    "inactive": ("active",),
}


@dataclass(frozen=True)
class Volunteer(TimestampedRecord):
    code: str
    name: str
    email: str
    skills: str
    joined_on: str | None
    status: str
    notes: str

    @property
    def schedulable(self) -> bool:
        return self.status == "active"


_VOLUNTEERS = Family("volunteers", Volunteer, "volunteer")
_VOLUNTEER_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 200),
    "email": ("optional_text", 200),
    "skills": ("optional_text", 300),
    "notes": ("optional_text", 500),
}
