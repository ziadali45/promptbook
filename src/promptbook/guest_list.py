"""Guest list: names on the door for a performance.

Hosts put guests on the list; door staff mark arrivals.
No-shows are the seats held empty all night.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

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
