"""Guest list: names on the door for a performance.

Hosts put guests on the list; door staff mark arrivals.
No-shows are the seats held empty all night.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts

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
        },
        actor,
        now,
    )


def mark_guest_arrived(
    conn: Conn,
    entry_id: int,
    *,
    actor: str,
    arrived: bool = True,
    now: Stamp = None,
) -> GuestListEntry:
    """Mark a listed guest arrived or no-show at the door."""
    entry = get_guest_list_entry(conn, entry_id)
    if entry.status != "listed":
        raise conflict("guest_list_closed", "guest entry is already settled")
    return _ENTRIES.update(
        conn,
        entry_id,
        {"status": "arrived" if arrived else "no_show"},
        actor,
        now,
    )


def guest_list_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Listed parties, seats held, arrivals, and no-shows."""
    guest_rows = query_dicts(
        conn,
        """
        SELECT host, seats, status
        FROM guest_list_entries
        WHERE performance_id = ? AND status != 'removed'
        """,
        (performance_id,),
    )
    arrived = [row for row in guest_rows if row["status"] == "arrived"]
    no_show = [row for row in guest_rows if row["status"] == "no_show"]
    return {
        "performance_id": performance_id,
        "parties": len(guest_rows),
        "seats_held": sum(int(row["seats"]) for row in guest_rows),
        "arrived_parties": len(arrived),
        "arrived_seats": sum(int(row["seats"]) for row in arrived),
        "no_show_parties": len(no_show),
        "no_show_seats": sum(int(row["seats"]) for row in no_show),
        "hosts": len({str(row["host"]) for row in guest_rows if str(row["host"]).strip()}),
    }
