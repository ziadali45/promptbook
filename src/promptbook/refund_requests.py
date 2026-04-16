"""Ticket refund requests: approval before money moves.

A request caps seats and amount at what the sale actually
took; approval and payment are separate steps so the box
office can reconcile promised refunds against paid ones.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.ticketing import get_sale
from promptbook.timeutil import parse_date

REFUND_REASONS = ("customer_request", "cancelled_show", "duplicate", "access")
REFUND_STATUSES = ("pending", "approved", "paid", "refused")


@dataclass(frozen=True)
class RefundRequest(TimestampedRecord):
    sale_id: int
    requested_on: str
    seats: int
    amount_cents: int
    reason: str
    status: str
    decided_by: str
    notes: str


_REQUESTS = Family("ticket_refund_requests", RefundRequest, "refund_request")
get_refund_request = _REQUESTS.get
list_refund_requests = _REQUESTS.child_lister(
    get_sale, "sale_id", "requested_on", status_choices=REFUND_STATUSES
)
