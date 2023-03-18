"""Ticketing: ticket types and box-office sales.

Sales are exact USD cents. A sale cannot exceed the
performance capacity or its ticket type allocation, and
only performances on sale (or sold out, for returns) take
sales. Refunds and exchanges are status moves, never
deletions, so the box office can reconcile.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import apply_status, check_transition
from promptbook.validation import FieldSpec, clean_fields, require_present

CHANNELS = ("box_office", "online", "phone", "group", "comp")
SALE_STATUSES = ("confirmed", "refunded", "exchanged", "cancelled")
SALE_TRANSITIONS = {
    "confirmed": ("refunded", "exchanged", "cancelled"),
    "refunded": (),
    "exchanged": (),
    "cancelled": (),
}


@dataclass(frozen=True)
class TicketType(TimestampedRecord):
    performance_id: int
    code: str
    name: str
    price_cents: int
    allocation: int | None
    active: int
