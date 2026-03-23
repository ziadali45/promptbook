"""Dressing room assignments: who sits where backstage.

One mirror per person per production while assigned;
the summary is the call-board list by room.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp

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


def assign_dressing_room(
    conn: Conn,
    production_id: int,
    person_id: int,
    *,
    actor: str,
    room: str,
    mirror_number: int = 0,
    now: Stamp = None,
) -> DressingRoomAssignment:
    """Assign a person a mirror in a dressing room."""
    get_production(conn, production_id)
    get_person(conn, person_id)
    if not room.strip():
        raise validation("dressing_room_empty", "room is required")
    taken = conn.execute(
        """
        SELECT id FROM dressing_room_assignments
        WHERE production_id = ? AND status = 'assigned'
          AND (person_id = ? OR (room = ? AND mirror_number = ? AND mirror_number > 0))
        """,
        (production_id, person_id, room.strip(), mirror_number),
    ).fetchone()
    if taken is not None:
        raise conflict("dressing_room_taken", "person or mirror already assigned")
    return _ASSIGNMENTS.create(
        conn,
        {
            "production_id": production_id,
            "person_id": person_id,
            "room": room.strip(),
            "mirror_number": mirror_number,
            "status": "assigned",
            "notes": "",
        },
        actor,
        now,
    )
