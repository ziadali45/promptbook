"""Interval orders: drinks pre-ordered for the break.

The bar pours against the list during act one; unclaimed
orders are the waste figure the front-of-house lead
watches after each performance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp
from promptbook.validation import clean_value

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

_MONEY = ("money_cents", (0, 2_000_000_000, True))


def place_interval_order(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    customer: str,
    items: str,
    total_cents: Any = 0,
    now: Stamp = None,
) -> IntervalOrder:
    """Place one interval order for a performance."""
    get_performance(conn, performance_id)
    if not customer.strip() or not items.strip():
        raise validation("interval_order_empty", "customer and items are required")
    return _ORDERS.create(
        conn,
        {
            "performance_id": performance_id,
            "customer": customer.strip(),
            "items": items.strip(),
            "total_cents": int(clean_value("total_cents", total_cents, _MONEY)),
            "status": "placed",
            "notes": "",
        },
        actor,
        now,
    )
