"""Dressing room assignments: who sits where backstage.

One mirror per person per production while assigned;
the summary is the call-board list by room.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts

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


def dressing_room_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Assigned people by room, busiest room first."""
    rows = query_dicts(
        conn,
        """
        SELECT room, person_id, mirror_number
        FROM dressing_room_assignments
        WHERE production_id = ? AND status = 'assigned'
        """,
        (production_id,),
    )
    by_room: dict[str, int] = {}
    for row in rows:
        room = str(row["room"])
        by_room[room] = by_room.get(room, 0) + 1
    rooms = [
        {"room": room, "people": count}
        for room, count in sorted(by_room.items(), key=lambda item: (-item[1], item[0]))
    ]
    return {
        "production_id": production_id,
        "assigned": len(rows),
        "rooms": rooms,
        "room_count": len(rooms),
        "busiest_room": rooms[0]["room"] if rooms else "",
        "busiest_people": rooms[0]["people"] if rooms else 0,
        "without_mirror": sum(1 for row in rows if int(row["mirror_number"]) == 0),
    }
