"""Ticket waitlist: first come, first served for sold-out shows."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

STATUSES = ("waiting", "offered", "left", "fulfilled")


@dataclass(frozen=True)
class WaitlistEntry(TimestampedRecord):
    performance_id: int
    buyer_name: str
    buyer_email: str
    quantity: int
    status: str
    joined_on: str
    offered_on: str | None
    notes: str


_WAITLIST = Family("ticket_waitlist", WaitlistEntry, "waitlist_entry")
get_waitlist_entry = _WAITLIST.get
list_waitlist = _WAITLIST.child_lister(
    get_performance, "performance_id", "joined_on", status_choices=STATUSES
)
