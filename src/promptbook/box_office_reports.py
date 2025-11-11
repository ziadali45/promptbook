"""Box-office channel and complimentary-seat reports.

Split from the sales analytics so channel mix and comp
share live beside the ticketing rules they summarise.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import share_bp, window, with_share, with_total_share
from promptbook.errors import conflict
from promptbook.performances import get_performance
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts


def sales_by_channel(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Confirmed ticket revenue and refund share per sales channel."""
    channels = query_dicts(
        conn,
        """
        SELECT channel,
               SUM(status = 'confirmed') AS orders,
               SUM(CASE WHEN status = 'confirmed' THEN quantity ELSE 0 END) AS seats,
               SUM(CASE WHEN status = 'confirmed' THEN total_cents ELSE 0 END)
                   AS revenue_cents,
               SUM(CASE WHEN status = 'refunded' THEN total_cents ELSE 0 END)
                   AS refunded_cents
        FROM ticket_sales WHERE sold_on BETWEEN ? AND ?
        GROUP BY channel ORDER BY revenue_cents DESC, channel
        """,
        window(since, until),
    )
    return with_total_share(channels, "revenue_share_bp", "revenue_cents")


def complimentary_share(conn: Conn, *, since: str, until: str) -> dict[str, Any]:
    """Free seats as a share of everything confirmed in a window."""
    totals = query_dicts(
        conn,
        """
        SELECT COALESCE(SUM(quantity), 0) AS seats,
               COALESCE(SUM(CASE WHEN unit_price_cents = 0
                            THEN quantity ELSE 0 END), 0) AS comp_seats,
               COALESCE(SUM(total_cents), 0) AS revenue_cents,
               COUNT(DISTINCT performance_id) AS performances
        FROM ticket_sales
        WHERE status = 'confirmed' AND sold_on BETWEEN ? AND ?
        """,
        window(since, until),
    )[0]
    totals["comp_bp"] = share_bp(int(totals["comp_seats"]), int(totals["seats"]))
    totals["paid_seats"] = int(totals["seats"]) - int(totals["comp_seats"])
    return totals


def capacity_by_production(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Seats offered, sold, and fill share per production in a window."""
    capacities = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title,
               COUNT(DISTINCT perf.id) AS performances,
               COALESCE(SUM(perf.capacity), 0) AS seats_offered,
               COALESCE(SUM(sold.quantity), 0) AS seats_sold
        FROM productions p
        JOIN performances perf ON perf.production_id = p.id
        LEFT JOIN (
            SELECT performance_id, SUM(quantity) AS quantity
            FROM ticket_sales WHERE status = 'confirmed'
            GROUP BY performance_id
        ) sold ON sold.performance_id = perf.id
        WHERE perf.performance_on BETWEEN ? AND ?
          AND perf.status != 'cancelled'
        GROUP BY p.id, p.title
        ORDER BY seats_sold DESC, p.title
        """,
        window(since, until),
    )
    return with_share(capacities, "fill_bp", "seats_sold", "seats_offered")


def refund_rate_by_production(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Refunded share of gross ticket value per production."""
    refund_rates = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title,
               SUM(CASE WHEN s.status = 'confirmed' THEN s.total_cents ELSE 0 END)
                   AS kept_cents,
               SUM(CASE WHEN s.status = 'refunded' THEN s.total_cents ELSE 0 END)
                   AS refunded_cents,
               SUM(s.status = 'refunded') AS refund_orders
        FROM ticket_sales s
        JOIN performances perf ON perf.id = s.performance_id
        JOIN productions p ON p.id = perf.production_id
        WHERE s.sold_on BETWEEN ? AND ?
        GROUP BY p.id, p.title ORDER BY refunded_cents DESC, p.title
        """,
        window(since, until),
    )
    for rate in refund_rates:
        gross_value = int(rate["kept_cents"]) + int(rate["refunded_cents"])
        rate["refund_bp"] = share_bp(int(rate["refunded_cents"]), gross_value)
    return refund_rates


def ticket_type_mix(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Seat and revenue mix per ticket type name across performances."""
    mix_start, mix_end = window(since, until)
    ticket_mix = query_dicts(
        conn,
        """
        SELECT t.name AS ticket_type, COUNT(DISTINCT t.id) AS offerings,
               COALESCE(SUM(s.quantity), 0) AS seats,
               COALESCE(SUM(s.total_cents), 0) AS revenue_cents,
               COALESCE(ROUND(AVG(t.price_cents)), 0) AS mean_price_cents
        FROM ticket_types t
        JOIN performances perf ON perf.id = t.performance_id
        LEFT JOIN ticket_sales s
          ON s.ticket_type_id = t.id AND s.status = 'confirmed'
        WHERE perf.performance_on BETWEEN ? AND ?
        GROUP BY t.name ORDER BY revenue_cents DESC, t.name
        """,
        (mix_start, mix_end),
    )
    mix_revenue = sum(int(mix_entry["revenue_cents"]) for mix_entry in ticket_mix)
    for mix_entry in ticket_mix:
        mix_entry["mix_bp"] = share_bp(int(mix_entry["revenue_cents"]), mix_revenue)
    return ticket_mix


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
    sold_row = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM ticket_sales"
        " WHERE performance_id = ? AND status = 'confirmed'",
        (performance_id,),
    ).fetchone()
    remaining = performance.capacity - int(sold_row[0])
    return {
        "performance_id": performance_id,
        "window_days": days,
        "seats_sold": seats,
        "revenue_cents": int(row[1]),
        "seats_per_day_bp": seats * 10000 // days,
        "remaining_seats": remaining,
        "days_to_sell_out": (remaining * days + seats - 1) // seats if seats else None,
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


def door_list(conn: Conn, performance_id: int) -> list[dict[str, Any]]:
    """Will-call list for the door: confirmed buyers by name.

    Grouped per buyer so front of house ticks one line
    per party, with comp tickets flagged for the house
    manager rather than hidden.
    """
    get_performance(conn, performance_id)
    return query_dicts(
        conn,
        """
        SELECT lower(buyer_email) AS buyer_email,
               MAX(buyer_name) AS buyer_name,
               SUM(quantity) AS tickets,
               SUM(channel = 'comp') AS comp_orders,
               COUNT(*) AS orders
        FROM ticket_sales
        WHERE performance_id = ? AND status = 'confirmed'
        GROUP BY lower(buyer_email), buyer_name
        ORDER BY buyer_name, buyer_email
        """,
        (performance_id,),
    )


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


def advance_sales_curve(conn: Conn, performance_id: int) -> list[dict[str, Any]]:
    """Cumulative confirmed seats by days before curtain.

    Marketing reads the shape, not the total: a curve
    that only moves in the final week needs a different
    push from one that sold steadily from on-sale.
    """
    performance = get_performance(conn, performance_id)
    rows = query_dicts(
        conn,
        """
        SELECT CAST(julianday(?) - julianday(sold_on) AS INTEGER)
                   AS days_before,
               SUM(quantity) AS seats,
               SUM(total_cents) AS gross_cents
        FROM ticket_sales
        WHERE performance_id = ? AND status = 'confirmed'
        GROUP BY days_before
        ORDER BY days_before DESC
        """,
        (performance.performance_on, performance_id),
    )
    running_seats = 0
    running_gross = 0
    for row in rows:
        running_seats += int(row["seats"])
        running_gross += int(row["gross_cents"])
        row["cumulative_seats"] = running_seats
        row["cumulative_gross_cents"] = running_gross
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
        "occupancy_bp": share_bp(sold, performance.capacity),
    }


def channel_mix(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Confirmed sales share by channel for a production.

    Online share drives booking-fee negotiations; comp
    share is shown, not folded into box office, so the
    paid mix stays honest.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT s.channel,
               COUNT(*) AS orders,
               SUM(s.quantity) AS tickets,
               SUM(s.total_cents) AS gross_cents
        FROM ticket_sales s
        JOIN performances pf ON pf.id = s.performance_id
        WHERE pf.production_id = ? AND s.status = 'confirmed'
        GROUP BY s.channel
        ORDER BY gross_cents DESC, s.channel
        """,
        (production_id,),
    )
    total_tickets = sum(int(row["tickets"]) for row in rows)
    for row in rows:
        tickets = int(row["tickets"])
        row["ticket_share_bp"] = share_bp(tickets, total_tickets)
    return rows


def refund_rate_by_channel(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Refunded share of tickets sold, per sales channel.

    A channel with a high refund rate is either selling
    to the wrong audience or describing the show badly;
    either way the box office should see it by channel,
    not blended into one house rate.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT s.channel, s.status, SUM(s.quantity) AS tickets
        FROM ticket_sales s
        JOIN performances pf ON pf.id = s.performance_id
        WHERE pf.production_id = ?
        GROUP BY s.channel, s.status
        """,
        (production_id,),
    )
    by_channel: dict[str, dict[str, int]] = {}
    for row in rows:
        bucket = by_channel.setdefault(
            str(row["channel"]), {"sold": 0, "refunded": 0, "exchanged": 0}
        )
        if row["status"] == "confirmed":
            bucket["sold"] += int(row["tickets"])
        elif row["status"] in ("refunded", "exchanged"):
            bucket[str(row["status"])] += int(row["tickets"])
    report = []
    for channel in sorted(by_channel):
        counts = by_channel[channel]
        issued = counts["sold"] + counts["refunded"] + counts["exchanged"]
        report.append(
            {
                "channel": channel,
                **counts,
                "issued": issued,
                "refund_bp": share_bp(counts["refunded"], issued),
            }
        )
    return report


def box_office_summary(conn: Conn, performance_id: int) -> list[dict[str, Any]]:
    """Sales by status and channel for one performance."""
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
    """Confirmed sales per ticket type for one performance."""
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
    sold_row = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM ticket_sales"
        " WHERE performance_id = ? AND status = 'confirmed'",
        (performance_id,),
    ).fetchone()
    remaining = performance.capacity - int(sold_row[0])
    for row in rows:
        row["capacity"] = performance.capacity
        row["remaining"] = remaining
    return rows


def daily_takings(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Confirmed takings per selling day across the house.

    Cash reconciliation runs on selling days, not
    performance days; refunds are shown on the day the
    sale was made, matching the original receipt.
    """
    return query_dicts(
        conn,
        """
        SELECT sold_on,
               SUM(status = 'confirmed') AS confirmed_orders,
               SUM(CASE WHEN status = 'confirmed' THEN quantity ELSE 0 END)
                   AS tickets,
               SUM(CASE WHEN status = 'confirmed' THEN total_cents ELSE 0 END)
                   AS gross_cents,
               SUM(CASE WHEN status = 'refunded' THEN total_cents ELSE 0 END)
                   AS refunded_cents
        FROM ticket_sales
        WHERE sold_on BETWEEN ? AND ?
        GROUP BY sold_on
        ORDER BY sold_on
        """,
        window(since, until),
    )


def buyer_repeat_rate(conn: Conn, *, since: str, until: str) -> dict[str, Any]:
    """How many buyers in a window had bought before it.

    Repeat buyers are the cheapest audience to keep;
    the rate separates a loyal house from one refilling
    from scratch every production.
    """
    rows = query_dicts(
        conn,
        """
        SELECT lower(buyer_email) AS email, MIN(sold_on) AS first_on,
               MAX(sold_on) AS last_on, COUNT(*) AS orders
        FROM ticket_sales
        WHERE status = 'confirmed' AND buyer_email != ''
        GROUP BY lower(buyer_email)
        """,
    )
    start, end = window(since, until)
    active = [row for row in rows if start <= str(row["last_on"]) <= end]
    repeat = [row for row in active if str(row["first_on"]) < start]
    return {
        "since": start,
        "until": end,
        "buyers": len(active),
        "repeat_buyers": len(repeat),
        "repeat_rate_bp": share_bp(len(repeat), len(active)),
        "orders": sum(int(row["orders"]) for row in active),
    }
