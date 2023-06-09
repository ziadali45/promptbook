"""People depth: availability, skills, contacts, training."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.validation import FieldSpec

AVAILABILITY_KINDS = ("available", "unavailable", "preferred_off")


@dataclass(frozen=True)
class Availability(TimestampedRecord):
    person_id: int
    kind: str
    starts_on: str
    ends_on: str
    notes: str


_AVAILABILITY = Family("availability", Availability, "availability")
_AVAILABILITY_SPECS: dict[str, FieldSpec] = {
    "kind": ("choice", AVAILABILITY_KINDS),
    "notes": ("optional_text", 500),
}

get_availability = _AVAILABILITY.get
list_availability = _AVAILABILITY.child_lister(get_person, "person_id", "starts_on")
update_availability = _AVAILABILITY.updater(_AVAILABILITY_SPECS)

