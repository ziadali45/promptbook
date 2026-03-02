"""Ticket exchanges: moving a sale to another performance.

The original sale is marked exchanged and the register
keeps the from/to performances, seats, and fee so the
box office can explain the movement at reconciliation.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.ticketing import get_sale

STATUSES = ("completed", "reversed")


@dataclass(frozen=True)
class TicketExchange(TimestampedRecord):
    sale_id: int
    from_performance_id: int
    to_performance_id: int
    seats: int
    fee_cents: int
    exchanged_on: str
    status: str
    notes: str


_EXCHANGES = Family("ticket_exchanges", TicketExchange, "ticket_exchange")
get_ticket_exchange = _EXCHANGES.get
list_ticket_exchanges = _EXCHANGES.child_lister(
    get_sale, "sale_id", "exchanged_on", status_choices=STATUSES
)
