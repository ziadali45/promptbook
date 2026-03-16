"""Cloakroom tickets: coats checked per performance.

Ticket numbers are unique while an item is checked in;
unclaimed items at the end of the night are the list
front of house works from the next morning.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp
from promptbook.validation import clean_value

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

_MONEY = ("money_cents", (0, 2_000_000_000, True))


def check_cloakroom_item(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    ticket_number: str,
    items: str = "",
    fee_cents: Any = 0,
    now: Stamp = None,
) -> CloakroomTicket:
    """Check an item in under a free ticket number."""
    get_performance(conn, performance_id)
    if not ticket_number.strip():
        raise validation("cloakroom_ticket_empty", "ticket number is required")
    taken = conn.execute(
        """
        SELECT id FROM cloakroom_tickets
        WHERE performance_id = ? AND ticket_number = ? AND status = 'checked'
        """,
        (performance_id, ticket_number.strip()),
    ).fetchone()
    if taken is not None:
        raise conflict("cloakroom_ticket_taken", "ticket number is already checked in")
    return _TICKETS.create(
        conn,
        {
            "performance_id": performance_id,
            "ticket_number": ticket_number.strip(),
            "items": items.strip(),
            "fee_cents": int(clean_value("fee_cents", fee_cents, _MONEY)),
            "status": "checked",
            "notes": "",
        },
        actor,
        now,
    )
