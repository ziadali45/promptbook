"""Dressing room assignments: who sits where backstage.

One mirror per person per production while assigned;
the summary is the call-board list by room.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production

STATUSES = ("assigned", "moved", "released")


@dataclass(frozen=True)
class DressingRoomAssignment(TimestampedRecord):
    production_id: int
    person_id: int
    room: str
    mirror_number: int
    status: str
    notes: str


_ASSIGNMENTS = Family(
    "dressing_room_assignments", DressingRoomAssignment, "dressing_room_assignment"
)
get_dressing_room_assignment = _ASSIGNMENTS.get
list_dressing_room_assignments = _ASSIGNMENTS.child_lister(
    get_production, "production_id", "room", status_choices=STATUSES
)
