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
        raise conflict("order_window_invalid", "goods cannot be needed before ordering")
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


def approve_order(
    conn: Conn, order_id: int, *, actor: str, approved_by: str, now: Stamp = None
) -> PurchaseOrder:
    """Approve a draft order with a named approver."""
    approver = approved_by.strip() if isinstance(approved_by, str) else ""
    if not approver:
        raise conflict("order_approver_required", "approval needs a named approver")
    with mutation(conn, actor, now) as (_actor, stamp):
        order = get_order(conn, order_id)
        if order.status != "draft":
            raise conflict("order_not_draft", "only a draft order can be approved")
        if order.total_cents <= 0:
            raise conflict("order_empty", "an order with no total cannot be approved")
        update_row(
            conn,
            "purchase_orders",
            order_id,
            {"status": "approved", "approved_by": approver, "updated_at": stamp},
        )
        audit_event(
            conn,
            _actor,
            stamp,
            "purchase_order.approved",
            "purchase_order",
            order_id,
            approver,
        )
    return get_order(conn, order_id)


def _order_guard(conn: Conn, order: PurchaseOrder, target: str, extra: dict[str, Any]) -> None:
    if target == "approved":
        raise conflict(
            "order_approve_via_approve",
            "approve through approve so the approver is recorded",
        )


set_order_status = status_setter(
    "purchase_orders",
    "purchase_order",
    get_order,
    ORDER_STATUSES,
    ORDER_TRANSITIONS,
    guard=_order_guard,
)

LINE_STATUSES = ("open", "part_received", "complete", "cancelled")


@dataclass(frozen=True)
class PurchaseOrderLine(TimestampedRecord):
    order_id: int
    description: str
    quantity: int
    unit_price_cents: int
    received_quantity: int
    status: str
    notes: str

    @property
    def line_total_cents(self) -> int:
        return self.quantity * self.unit_price_cents

    @property
    def outstanding_quantity(self) -> int:
        return self.quantity - self.received_quantity


_LINES = Family("purchase_order_lines", PurchaseOrderLine, "purchase_order_line")
_LINE_SPECS: dict[str, FieldSpec] = {
    "description": ("text", 240),
    "quantity": ("int", (1, 100000, False)),
    "unit_price_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_line = _LINES.get
update_line = _LINES.updater(_LINE_SPECS)
list_lines = _LINES.child_lister(get_order, "order_id", "id", LINE_STATUSES)


def add_line(
    conn: Conn, order_id: int, *, actor: str, now: Stamp = None, **values: Any
) -> PurchaseOrderLine:
    """Add a line to a draft order, keeping its total current."""
    line_values = clean_fields(values, _LINE_SPECS, partial=False)
    require_present(line_values, "purchase_order_line", "description")
    quantity = line_values.get("quantity") or 1
    unit_price = line_values.get("unit_price_cents") or 0
    with mutation(conn, actor, now) as (_actor, stamp):
        order = get_order(conn, order_id)
        if order.status != "draft":
            raise conflict("order_not_draft", "lines change only on a draft order")
        line_row = {
            **line_values,
            "order_id": order_id,
            "quantity": quantity,
            "unit_price_cents": unit_price,
            "received_quantity": 0,
            "status": "open",
        }
        created = _LINES.create(conn, line_row, actor, now)
        update_row(
            conn,
            "purchase_orders",
            order_id,
            {
                "total_cents": order.total_cents + quantity * unit_price,
                "updated_at": stamp,
            },
        )
        return created


def receive_line(
    conn: Conn, line_id: int, *, actor: str, quantity: int, now: Stamp = None
) -> PurchaseOrderLine:
    """Receive goods against a line, never past its quantity."""
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        raise conflict("receipt_quantity_invalid", "receipt needs a positive quantity")
    with mutation(conn, actor, now) as (_actor, stamp):
        line = get_line(conn, line_id)
        order = get_order(conn, line.order_id)
        if order.status not in ("approved", "ordered", "part_received"):
            raise conflict(
                "order_not_receivable",
                f"a {order.status} order cannot receive goods",
            )
        if quantity > line.outstanding_quantity:
            raise conflict(
                "receipt_over_quantity",
                "receipt would pass the quantity ordered",
            )
        received_now = line.received_quantity + quantity
        line_status = "complete" if received_now == line.quantity else "part_received"
        update_row(
            conn,
            "purchase_order_lines",
            line_id,
            {
                "received_quantity": received_now,
                "status": line_status,
                "updated_at": stamp,
            },
        )
        remaining = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS open_lines FROM purchase_order_lines
            WHERE order_id = ? AND status != 'complete'
              AND status != 'cancelled'
            """,
            (line.order_id,),
        )
        order_status = "received" if int(remaining[0]["open_lines"]) == 0 else "part_received"
        update_row(
            conn,
            "purchase_orders",
            line.order_id,
            {"status": order_status, "updated_at": stamp},
        )
        audit_event(
            conn,
            _actor,
            stamp,
            "purchase_order_line.received",
            "purchase_order_line",
            line_id,
            str(quantity),
        )
    return get_line(conn, line_id)


def spend_by_supplier(conn: Conn) -> list[dict[str, Any]]:
    """Order totals and counts per supplier."""
    return query_dicts(
        conn,
        """
        SELECT supplier, COUNT(*) AS orders,
               SUM(total_cents) AS total_cents,
               SUM(CASE WHEN status IN ('approved', 'ordered',
                                        'part_received')
                        THEN total_cents ELSE 0 END)
                   AS committed_cents
        FROM purchase_orders
        WHERE status != 'cancelled'
        GROUP BY supplier
        ORDER BY total_cents DESC, supplier
        """,
    )


def overdue_orders(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Orders needed by a date and not fully received."""
    order_day = as_of_day(as_of)
    return query_dicts(
        conn,
        """
        SELECT o.id AS order_id, o.code, o.supplier, o.needed_on,
               o.total_cents, o.status,
               CAST(julianday(?) - julianday(o.needed_on)
                    AS INTEGER) AS days_overdue
        FROM purchase_orders o
        WHERE o.needed_on IS NOT NULL AND o.needed_on < ?
          AND o.status IN ('approved', 'ordered', 'part_received')
        ORDER BY o.needed_on, o.code
        """,
        (order_day, order_day),
    )
