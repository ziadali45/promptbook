"""Cloakroom tickets: coats checked per performance.

Ticket numbers are unique while an item is checked in;
unclaimed items at the end of the night are the list
front of house works from the next morning.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

STATUSES = ("checked", "claimed", "unclaimed", "lost")


@dataclass(frozen=True)
class CloakroomTicket(TimestampedRecord):
    performance_id: int
    ticket_number: str
    items: str
    fee_cents: int
    status: str
    notes: str


_TICKETS = Family("cloakroom_tickets", CloakroomTicket, "cloakroom_ticket")
get_cloakroom_ticket = _TICKETS.get
list_cloakroom_tickets = _TICKETS.child_lister(
    get_performance, "performance_id", "ticket_number", status_choices=STATUSES
)
