"""Purchase orders, lines, approval, and goods receipt.

Lines are added while an order is a draft and keep its
total current; approval needs a named approver and a
non-zero total, and receipt can never pass the quantity
ordered on a line.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.timeutil import as_of_day, parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

ORDER_STATUSES = (
    "draft",
    "approved",
    "ordered",
    "part_received",
    "received",
    "cancelled",
)
ORDER_TRANSITIONS = {
    "draft": ("approved", "cancelled"),
    "approved": ("ordered", "cancelled"),
    "ordered": ("part_received", "received", "cancelled"),
    "part_received": ("received",),
    "received": (),
    "cancelled": ("draft",),
}


@dataclass(frozen=True)
class PurchaseOrder(TimestampedRecord):
    code: str
    supplier: str
    production_id: int | None
    ordered_on: str | None
    needed_on: str | None
    total_cents: int
    approved_by: str
    status: str
    notes: str


_ORDERS = Family("purchase_orders", PurchaseOrder, "purchase_order")
_ORDER_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "supplier": ("text", 160),
    "notes": ("optional_text", 500),
}
get_order = _ORDERS.get
update_order = _ORDERS.updater(_ORDER_SPECS, unique_field="code")
list_orders = _ORDERS.lister("code", {"status": ORDER_STATUSES}, active=False)


def create_order(
    conn: Conn,
    *,
    actor: str,
    production_id: int | None = None,
    ordered_on: str | None = None,
    needed_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> PurchaseOrder:
    """Draft a purchase order against a supplier."""
    order_values = clean_fields(values, _ORDER_SPECS, partial=False)
    require_present(order_values, "purchase_order", "code", "supplier")
    if production_id is not None:
        get_production(conn, production_id)
    ordered_day = parse_date("ordered_on", ordered_on) if ordered_on else None
    needed_day = parse_date("needed_on", needed_on) if needed_on else None
    if ordered_day is not None and needed_day is not None and needed_day < ordered_day:
        raise conflict(
            "order_window_invalid", "goods cannot be needed before ordering"
        )
    order_row = {
        **order_values,
        "production_id": production_id,
        "ordered_on": ordered_day.isoformat() if ordered_day else None,
        "needed_on": needed_day.isoformat() if needed_day else None,
        "total_cents": 0,
        "approved_by": "",
        "status": "draft",
    }
    return _ORDERS.create(conn, order_row, actor, now, unique_field="code")
