"""Interval orders: drinks pre-ordered for the break.

The bar pours against the list during act one; unclaimed
orders are the waste figure the front-of-house lead
watches after each performance.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

STATUSES = ("placed", "collected", "unclaimed", "cancelled")


@dataclass(frozen=True)
class IntervalOrder(TimestampedRecord):
    performance_id: int
    customer: str
    items: str
    total_cents: int
    status: str
    notes: str


_ORDERS = Family("interval_orders", IntervalOrder, "interval_order")
get_interval_order = _ORDERS.get
list_interval_orders = _ORDERS.child_lister(
    get_performance, "performance_id", "id", status_choices=STATUSES
)
