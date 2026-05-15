"""Ticket price changes: dynamic pricing with a paper trail.

Applying a change updates the ticket type and records the
old and new prices in one transaction; reverting restores
the old price and marks the change, never deletes it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.ticketing import get_ticket_type
from promptbook.timeutil import parse_date

PRICE_REASONS = ("dynamic", "concession", "correction", "promotion")
PRICE_STATUSES = ("applied", "reverted")


@dataclass(frozen=True)
class PriceChange(TimestampedRecord):
    ticket_type_id: int
    changed_on: str
    old_price_cents: int
    new_price_cents: int
    reason: str
    status: str
    notes: str


_CHANGES = Family("ticket_price_changes", PriceChange, "price_change")
get_price_change = _CHANGES.get
