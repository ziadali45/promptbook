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
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields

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


_TYPES = Family("ticket_types", TicketType, "ticket_type")
_TYPE_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 120),
    "price_cents": ("money_cents", (0, 10_000_000, False)),
    "allocation": ("int", (0, 100000, False)),
}

get_ticket_type = _TYPES.get
list_ticket_types = _TYPES.child_lister(get_performance, "performance_id", "code")
set_ticket_type_active = _TYPES.active
update_ticket_type = _TYPES.updater(
    _TYPE_SPECS,
    unique_field="code",
    unique_scope=lambda ticket_type: {"performance_id": ticket_type.performance_id},
)


create_ticket_type = _TYPES.child_creator(
    get_performance,
    "performance_id",
    _TYPE_SPECS,
    "code",
    "name",
    defaults={"price_cents": 0, "active": 1},
    unique_field="code",
    unique_scope_fields=("performance_id",),
)


@dataclass(frozen=True)
class TicketSale(TimestampedRecord):
    performance_id: int
    ticket_type_id: int
    quantity: int
    unit_price_cents: int
    total_cents: int
    channel: str
    buyer_name: str
    buyer_email: str
    status: str
    sold_on: str
    notes: str


_SALES = Family("ticket_sales", TicketSale, "ticket_sale")
_SALE_SPECS: dict[str, FieldSpec] = {
    "quantity": ("int", (1, 10000, False)),
    "channel": ("choice", CHANNELS),
    "buyer_name": ("optional_text", 160),
    "buyer_email": ("optional_text", 160),
    "notes": ("optional_text", 500),
}

get_sale = _SALES.get
update_sale = _SALES.updater(
    {
        "buyer_name": ("optional_text", 160),
        "buyer_email": ("optional_text", 160),
        "notes": ("optional_text", 500),
    }
)
list_sales = _SALES.child_lister(
    get_performance, "performance_id", "id", status_choices=SALE_STATUSES
)


def sold_quantity(conn: Conn, performance_id: int, ticket_type_id: int | None = None) -> int:
    if ticket_type_id is None:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(quantity), 0) FROM ticket_sales
            WHERE performance_id = ? AND status = 'confirmed'
            """,
            (performance_id,),
        ).fetchone()
    else:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(quantity), 0) FROM ticket_sales
            WHERE performance_id = ? AND ticket_type_id = ?
              AND status = 'confirmed'
            """,
            (performance_id, ticket_type_id),
        ).fetchone()
    return int(row[0])


def sell_tickets(
    conn: Conn,
    performance_id: int,
    ticket_type_id: int,
    *,
    actor: str,
    sold_on: str,
    now: Stamp = None,
    **values: Any,
) -> TicketSale:
    # Capacity and allocation checks run inside the write
    # transaction so concurrent sales cannot both pass.
    with mutation(conn, actor, now):
        return _sell_tickets(
            conn,
            performance_id,
            ticket_type_id,
            actor=actor,
            sold_on=sold_on,
            now=now,
            **values,
        )


def _sell_tickets(
    conn: Conn,
    performance_id: int,
    ticket_type_id: int,
    *,
    actor: str,
    sold_on: str,
    now: Stamp = None,
    **values: Any,
) -> TicketSale:
    performance = get_performance(conn, performance_id)
    ticket_type = get_ticket_type(conn, ticket_type_id)
    if ticket_type.performance_id != performance_id:
        raise conflict(
            "ticket_type_mismatch",
            "ticket type belongs to another performance",
        )
    if performance.status != "on_sale":
        raise conflict("performance_not_on_sale", "performance is not on sale")
    if not ticket_type.active:
        raise conflict("ticket_type_inactive", "ticket type is inactive")
    cleaned = clean_fields(values, _SALE_SPECS, partial=False)
    quantity = cleaned.get("quantity") or 1
    channel = cleaned.get("channel") or "box_office"
    if sold_quantity(conn, performance_id) + quantity > performance.capacity:
        raise conflict("performance_sold_out", "sale exceeds performance capacity")
    if ticket_type.allocation is not None:
        allocated = sold_quantity(conn, performance_id, ticket_type_id)
        if allocated + quantity > ticket_type.allocation:
            raise conflict(
                "ticket_allocation_exceeded",
                "sale exceeds ticket type allocation",
            )
    unit_price = 0 if channel == "comp" else ticket_type.price_cents
    row = {
        **cleaned,
        "performance_id": performance_id,
        "ticket_type_id": ticket_type_id,
        "quantity": quantity,
        "unit_price_cents": unit_price,
        "total_cents": unit_price * quantity,
        "channel": channel,
        "status": "confirmed",
        "sold_on": parse_date("sold_on", sold_on).isoformat(),
    }
    return _SALES.create(conn, row, actor, now)


set_sale_status = status_setter(
    "ticket_sales", "ticket_sale", get_sale, SALE_STATUSES, SALE_TRANSITIONS
)


def box_office_summary(conn: Conn, performance_id: int) -> list[dict[str, Any]]:
    get_performance(conn, performance_id)
    return query_dicts(
        conn,
        """
        SELECT s.status, s.channel,
               COALESCE(SUM(s.quantity), 0) AS tickets,
               COALESCE(SUM(s.total_cents), 0) AS total_cents
        FROM ticket_sales s
        WHERE s.performance_id = ?
        GROUP BY s.status, s.channel
        ORDER BY s.status, s.channel
        """,
        (performance_id,),
    )


def sales_by_type(conn: Conn, performance_id: int) -> list[dict[str, Any]]:
    performance = get_performance(conn, performance_id)
    rows = query_dicts(
        conn,
        """
        SELECT t.id AS ticket_type_id, t.code, t.name,
               t.price_cents, t.allocation,
               COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.quantity ELSE 0 END), 0)
                   AS sold,
               COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.total_cents ELSE 0 END), 0)
                   AS total_cents
        FROM ticket_types t
        LEFT JOIN ticket_sales s ON s.ticket_type_id = t.id
        WHERE t.performance_id = ?
        GROUP BY t.id, t.code, t.name, t.price_cents, t.allocation
        ORDER BY t.code
        """,
        (performance_id,),
    )
    remaining = performance.capacity - sold_quantity(conn, performance_id)
    for row in rows:
        row["capacity"] = performance.capacity
        row["remaining"] = remaining
    return rows


def box_office_yield(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Average price and revenue per available seat.

    Complimentary tickets count in seats sold but add no
    revenue, so the average price is over paid tickets only;
    revenue per available seat spreads the gross over the
    whole house, which is the number a venue split uses.
    """
    performance = get_performance(conn, performance_id)
    row = conn.execute(
        """
        SELECT COALESCE(SUM(quantity), 0) AS sold,
               COALESCE(SUM(CASE WHEN unit_price_cents > 0
                                 THEN quantity ELSE 0 END), 0)
                   AS paid,
               COALESCE(SUM(total_cents), 0) AS gross_cents
        FROM ticket_sales
        WHERE performance_id = ? AND status = 'confirmed'
        """,
        (performance_id,),
    ).fetchone()
    sold, paid, gross = int(row[0]), int(row[1]), int(row[2])
    return {
        "performance_id": performance_id,
        "capacity": performance.capacity,
        "sold": sold,
        "paid_tickets": paid,
        "comp_tickets": sold - paid,
        "gross_cents": gross,
        "average_price_cents": gross // paid if paid else 0,
        "revenue_per_seat_cents": (gross // performance.capacity if performance.capacity else 0),
        "occupancy_bp": sold * 10000 // performance.capacity if performance.capacity else 0,
    }


def buyer_history(conn: Conn, *, email: str) -> list[dict[str, Any]]:
    """One buyer's confirmed and refunded sales, newest first.

    Email matching is case-insensitive because box-office
    staff type addresses by ear; the stored address is
    returned unchanged so a correction stays visible.
    """
    needle = email.strip().lower()
    if not needle:
        raise conflict("buyer_email_required", "an email is required")
    return query_dicts(
        conn,
        """
        SELECT s.id AS sale_id, p.code AS production_code,
               pf.performance_on, t.code AS ticket_type_code,
               s.quantity, s.total_cents, s.channel, s.status,
               s.sold_on, s.buyer_name, s.buyer_email
        FROM ticket_sales s
        JOIN performances pf ON pf.id = s.performance_id
        JOIN productions p ON p.id = pf.production_id
        JOIN ticket_types t ON t.id = s.ticket_type_id
        WHERE lower(s.buyer_email) = ?
        ORDER BY s.sold_on DESC, s.id DESC
        """,
        (needle,),
    )


def refund_queue(conn: Conn, performance_id: int) -> list[dict[str, Any]]:
    """Confirmed sales still owed a refund after cancellation.

    Only a cancelled performance has a queue; for any other
    status the answer is empty rather than an error, so the
    box office can poll it while a cancellation is decided.
    """
    performance = get_performance(conn, performance_id)
    if performance.status != "cancelled":
        return []
    return query_dicts(
        conn,
        """
        SELECT s.id AS sale_id, t.code AS ticket_type_code,
               s.quantity, s.total_cents, s.channel,
               s.buyer_name, s.buyer_email, s.sold_on
        FROM ticket_sales s
        JOIN ticket_types t ON t.id = s.ticket_type_id
        WHERE s.performance_id = ? AND s.status = 'confirmed'
          AND s.total_cents > 0
        ORDER BY s.sold_on, s.id
        """,
        (performance_id,),
    )


def partial_refund(
    conn: Conn,
    sale_id: int,
    *,
    actor: str,
    quantity: int,
    now: Stamp = None,
) -> TicketSale:
    """Refund part of a sale, splitting the refunded seats out.

    The original sale shrinks to the seats kept and a new
    refunded sale records the seats returned, so capacity
    and gross both reconcile without deleting history.
    """
    sale = get_sale(conn, sale_id)
    if sale.status != "confirmed":
        raise conflict("sale_not_confirmed", "only a confirmed sale can refund")
    if quantity <= 0 or quantity >= sale.quantity:
        raise conflict(
            "partial_refund_quantity",
            "refund quantity must be part of the sale",
        )
    with mutation(conn, actor, now):
        kept = sale.quantity - quantity
        _SALES.update(
            conn,
            sale_id,
            {"quantity": kept, "total_cents": kept * sale.unit_price_cents},
            actor,
            now,
        )
        return _SALES.create(
            conn,
            {
                "performance_id": sale.performance_id,
                "ticket_type_id": sale.ticket_type_id,
                "quantity": quantity,
                "unit_price_cents": sale.unit_price_cents,
                "total_cents": quantity * sale.unit_price_cents,
                "channel": sale.channel,
                "buyer_name": sale.buyer_name,
                "buyer_email": sale.buyer_email,
                "status": "refunded",
                "sold_on": sale.sold_on,
                "notes": f"Partial refund of sale {sale_id}",
            },
            actor,
            now,
        )


def group_quote(conn: Conn, ticket_type_id: int, *, quantity: int) -> dict[str, Any]:
    """Group price quote: 10% off ten or more, 20% off twenty.

    The quote is exact cents with the discount floored,
    matching what the box office would charge; it does
    not reserve seats or check remaining allocation.
    """
    ticket_type = get_ticket_type(conn, ticket_type_id)
    if quantity <= 0:
        raise conflict("quote_quantity_required", "a quote needs a quantity")
    discount_bp = 2000 if quantity >= 20 else 1000 if quantity >= 10 else 0
    gross_cents = ticket_type.price_cents * quantity
    discount_cents = gross_cents * discount_bp // 10000
    return {
        "ticket_type_id": ticket_type.id,
        "quantity": quantity,
        "unit_price_cents": ticket_type.price_cents,
        "gross_cents": gross_cents,
        "discount_bp": discount_bp,
        "discount_cents": discount_cents,
        "total_cents": gross_cents - discount_cents,
    }


def exchange_sale(
    conn: Conn,
    sale_id: int,
    *,
    actor: str,
    ticket_type_id: int,
    sold_on: str,
    now: Stamp = None,
) -> TicketSale:
    """Exchange a confirmed sale for another ticket type.

    The old sale is marked exchanged and a new confirmed
    sale carries the same seats at the new type's price;
    the difference is visible in the two totals rather
    than netted away.
    """
    sale = get_sale(conn, sale_id)
    if sale.status != "confirmed":
        raise conflict("sale_not_confirmed", "only a confirmed sale can exchange")
    with mutation(conn, actor, now):
        replacement = _sell_tickets(
            conn,
            sale.performance_id,
            ticket_type_id,
            actor=actor,
            sold_on=sold_on,
            now=now,
            quantity=sale.quantity,
            channel=sale.channel,
            buyer_name=sale.buyer_name,
            buyer_email=sale.buyer_email,
            notes=f"Exchange of sale {sale_id}",
        )
        _SALES.update(conn, sale_id, {"status": "exchanged"}, actor, now)
    return replacement


def comp_limit_status(conn: Conn, performance_id: int, *, limit_bp: int = 1000) -> dict[str, Any]:
    """Complimentary seats against the house comp limit.

    The default limit is a tenth of capacity; exceeding
    it is reported, not blocked here, because press and
    sponsor comps are sometimes approved beyond policy.
    """
    performance = get_performance(conn, performance_id)
    row = conn.execute(
        """
        SELECT COALESCE(SUM(quantity), 0) FROM ticket_sales
        WHERE performance_id = ? AND status = 'confirmed'
          AND unit_price_cents = 0
        """,
        (performance_id,),
    ).fetchone()
    comps = int(row[0])
    allowed = performance.capacity * limit_bp // 10000
    return {
        "performance_id": performance_id,
        "capacity": performance.capacity,
        "comp_tickets": comps,
        "limit_bp": limit_bp,
        "allowed_comps": allowed,
        "over_limit": comps > allowed,
        "remaining_comps": max(allowed - comps, 0),
    }


def sales_velocity(conn: Conn, performance_id: int, *, as_of: str, days: int = 7) -> dict[str, Any]:
    """Recent daily sales pace for one performance.

    Velocity counts confirmed seats sold inside the
    trailing window ending on ``as_of``; a sold-out
    forecast divides remaining seats by this pace.
    """
    performance = get_performance(conn, performance_id)
    if days <= 0:
        raise conflict("velocity_days_required", "days must be positive")
    row = conn.execute(
        """
        SELECT COALESCE(SUM(quantity), 0) AS seats,
               COALESCE(SUM(total_cents), 0) AS revenue_cents
        FROM ticket_sales
        WHERE performance_id = ? AND status = 'confirmed'
          AND sold_on > date(?, '-' || ? || ' days')
          AND sold_on <= ?
        """,
        (performance_id, as_of, days, as_of),
    ).fetchone()
    seats = int(row[0])
    remaining = performance.capacity - sold_quantity(conn, performance_id)
    return {
        "performance_id": performance_id,
        "window_days": days,
        "seats_sold": seats,
        "revenue_cents": int(row[1]),
        "seats_per_day_bp": seats * 10000 // days,
        "remaining_seats": remaining,
        "days_to_sell_out": (remaining * days + seats - 1) // seats if seats else None,
    }


def top_buyers(conn: Conn, *, limit: int = 10) -> list[dict[str, Any]]:
    """Highest-spending identified buyers across the box office."""
    if limit <= 0:
        raise conflict("limit_required", "limit must be positive")
    return query_dicts(
        conn,
        """
        SELECT lower(buyer_email) AS buyer_email,
               MAX(buyer_name) AS buyer_name,
               COUNT(*) AS orders,
               SUM(quantity) AS tickets,
               SUM(total_cents) AS spent_cents
        FROM ticket_sales
        WHERE status = 'confirmed' AND buyer_email != ''
        GROUP BY lower(buyer_email)
        ORDER BY spent_cents DESC, buyer_email
        LIMIT ?
        """,
        (limit,),
    )
