"""Rigging systems and their load inspections.

A flying or lifting system stays in service only while
its inspection is current. Completing an inspection
moves the system inspection dates with the result, and a
failed result takes the system out of service at once.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

SYSTEM_STATUSES = ("in_service", "out_of_service", "decommissioned")
SYSTEM_TRANSITIONS = {
    "in_service": ("out_of_service", "decommissioned"),
    "out_of_service": ("in_service", "decommissioned"),
    "decommissioned": (),
}


@dataclass(frozen=True)
class RiggingSystem(TimestampedRecord):
    code: str
    name: str
    venue_id: int | None
    production_id: int | None
    load_capacity_kg: int
    installed_on: str | None
    last_inspection_on: str | None
    next_inspection_on: str | None
    status: str
    notes: str

    @property
    def inspection_due(self) -> bool:
        return self.next_inspection_on is None


_SYSTEMS = Family("rigging_systems", RiggingSystem, "rigging_system")
_SYSTEM_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 200),
    "load_capacity_kg": ("int", (0, 100000, False)),
    "notes": ("optional_text", 500),
}
