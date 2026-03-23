"""Guest list: names on the door for a performance.

Hosts put guests on the list; door staff mark arrivals.
No-shows are the seats held empty all night.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp

STATUSES = ("listed", "arrived", "no_show", "removed")


@dataclass(frozen=True)
class GuestListEntry(TimestampedRecord):
    performance_id: int
    guest_name: str
    host: str
    seats: int
    status: str
    notes: str


_ENTRIES = Family("guest_list_entries", GuestListEntry, "guest_list_entry")
get_guest_list_entry = _ENTRIES.get
list_guest_list_entries = _ENTRIES.child_lister(
    get_performance, "performance_id", "guest_name", status_choices=STATUSES
)


def add_guest(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    guest_name: str,
    host: str = "",
    seats: int = 1,
    now: Stamp = None,
) -> GuestListEntry:
    """Put one guest party on the door list."""
    get_performance(conn, performance_id)
    if not guest_name.strip():
        raise validation("guest_name_empty", "guest name is required")
    if seats <= 0:
        raise conflict("guest_seats", "seats must be positive")
    listed = conn.execute(
        """
        SELECT id FROM guest_list_entries
        WHERE performance_id = ? AND lower(guest_name) = lower(?)
          AND status = 'listed'
        """,
        (performance_id, guest_name.strip()),
    ).fetchone()
    if listed is not None:
        raise conflict("guest_already_listed", "guest is already on the list")
    return _ENTRIES.create(
        conn,
        {
            "performance_id": performance_id,
            "guest_name": guest_name.strip(),
            "host": host.strip() or actor,
            "seats": seats,
            "status": "listed",
            "notes": "",
        },
        actor,
        now,
    )
