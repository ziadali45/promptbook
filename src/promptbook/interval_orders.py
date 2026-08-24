"""Interval orders: drinks pre-ordered for the break.

The bar pours against the list during act one; unclaimed
orders are the waste figure the front-of-house lead
watches after each performance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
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
        },
        actor,
        now,
    )


def settle_interval_order(
    conn: Conn,
    order_id: int,
    *,
    actor: str,
    collected: bool = True,
    now: Stamp = None,
) -> IntervalOrder:
    """Mark an order collected or unclaimed after the break."""
    order = get_interval_order(conn, order_id)
    if order.status != "placed":
        raise conflict("interval_order_closed", "order is already settled")
    return _ORDERS.update(
        conn,
        order_id,
        {"status": "collected" if collected else "unclaimed"},
        actor,
        now,
    )


def interval_order_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Orders, takings, and unclaimed waste for a performance."""
    interval_rows = query_dicts(
        conn,
        """
        SELECT status, total_cents
        FROM interval_orders
        WHERE performance_id = ? AND status != 'cancelled'
        """,
        (performance_id,),
    )
    unclaimed = [row for row in interval_rows if row["status"] == "unclaimed"]
    return {
        "performance_id": performance_id,
        "orders": len(interval_rows),
        "collected": count_status(interval_rows, "collected"),
        "unclaimed": len(unclaimed),
        "unclaimed_bp": int(len(unclaimed) * 10000 / len(interval_rows)) if interval_rows else 0,
        "takings_cents": sum(int(row["total_cents"]) for row in interval_rows),
        "waste_cents": sum(int(row["total_cents"]) for row in unclaimed),
    }
