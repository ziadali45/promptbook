"""Box-office analytics: capacity, pace, channels, refunds."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from promptbook.analytics_common import (
    as_of_date,
    require_limit,
    share_bp,
    window,
    with_share,
    with_total_share,
)
from promptbook.errors import not_found
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_date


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


def performance_fill_ranking(
    conn: Conn, *, since: str, until: str, limit: int = 20
) -> list[dict[str, Any]]:
    """Fullest performances in a window, emptiest seats exposed."""
    span_start, span_end = window(since, until)
    ranking = query_dicts(
        conn,
        """
        SELECT perf.id AS performance_id, perf.performance_on, p.title,
               perf.capacity,
               COALESCE(SUM(s.quantity), 0) AS seats_sold,
               COALESCE(SUM(s.total_cents), 0) AS revenue_cents
        FROM performances perf
        JOIN productions p ON p.id = perf.production_id
        LEFT JOIN ticket_sales s
          ON s.performance_id = perf.id AND s.status = 'confirmed'
        WHERE perf.performance_on BETWEEN ? AND ?
          AND perf.status != 'cancelled'
        GROUP BY perf.id, perf.performance_on, p.title, perf.capacity
        ORDER BY seats_sold DESC, perf.performance_on LIMIT ?
        """,
        (span_start, span_end, require_limit(limit)),
    )
    for ranked in ranking:
        ranked["fill_bp"] = share_bp(int(ranked["seats_sold"]), int(ranked["capacity"]))
        ranked["seats_left"] = max(int(ranked["capacity"]) - int(ranked["seats_sold"]), 0)
    return ranking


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
    start, end = window(since, until)
    mix = query_dicts(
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
        (start, end),
    )
    gross = sum(int(entry["revenue_cents"]) for entry in mix)
    for entry in mix:
        entry["mix_bp"] = share_bp(int(entry["revenue_cents"]), gross)
    return mix


def advance_sales_pace(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Daily confirmed sales pace: orders, seats, and revenue by day."""
    start, end = window(since, until)
    pace = query_dicts(
        conn,
        """
        SELECT sold_on, COUNT(*) AS orders, SUM(quantity) AS seats,
               SUM(total_cents) AS revenue_cents,
               COUNT(DISTINCT performance_id) AS performances
        FROM ticket_sales
        WHERE status = 'confirmed' AND sold_on BETWEEN ? AND ?
        GROUP BY sold_on ORDER BY sold_on
        """,
        (start, end),
    )
    running = 0
    for day in pace:
        running += int(day["revenue_cents"])
        day["cumulative_cents"] = running
    return pace


def venue_fill(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Seats offered, sold, and revenue per venue in a window."""
    start, end = window(since, until)
    venues = query_dicts(
        conn,
        """
        SELECT v.id AS venue_id, v.name, v.city,
               COUNT(DISTINCT perf.id) AS performances,
               COALESCE(SUM(perf.capacity), 0) AS seats_offered,
               COALESCE(SUM(sold.quantity), 0) AS seats_sold,
               COALESCE(SUM(sold.revenue), 0) AS revenue_cents
        FROM venues v
        JOIN performances perf ON perf.venue_id = v.id
        LEFT JOIN (
            SELECT performance_id, SUM(quantity) AS quantity,
                   SUM(total_cents) AS revenue
            FROM ticket_sales WHERE status = 'confirmed'
            GROUP BY performance_id
        ) sold ON sold.performance_id = perf.id
        WHERE perf.performance_on BETWEEN ? AND ?
          AND perf.status != 'cancelled'
        GROUP BY v.id, v.name, v.city
        ORDER BY revenue_cents DESC, v.name
        """,
        (start, end),
    )
    for venue in venues:
        venue["fill_bp"] = share_bp(int(venue["seats_sold"]), int(venue["seats_offered"]))
    return venues


def price_band_sales(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Confirmed sales grouped into ticket price bands."""
    start, end = window(since, until)
    bands = query_dicts(
        conn,
        """
        SELECT CASE
                 WHEN unit_price_cents = 0 THEN 'comp'
                 WHEN unit_price_cents < 1500 THEN 'under_15'
                 WHEN unit_price_cents < 3000 THEN '15_to_30'
                 WHEN unit_price_cents < 6000 THEN '30_to_60'
                 ELSE 'over_60' END AS price_band,
               COUNT(*) AS orders, SUM(quantity) AS seats,
               SUM(total_cents) AS revenue_cents
        FROM ticket_sales
        WHERE status = 'confirmed' AND sold_on BETWEEN ? AND ?
        GROUP BY price_band ORDER BY revenue_cents DESC, price_band
        """,
        (start, end),
    )
    gross = sum(int(band["revenue_cents"]) for band in bands)
    for band in bands:
        band["revenue_share_bp"] = share_bp(int(band["revenue_cents"]), gross)
    return bands


def sellout_forecast(conn: Conn, performance_id: int, *, as_of: str) -> dict[str, Any]:
    """Projected sellout date from the recent confirmed sales pace."""
    day = parse_date("as_of", as_of_date(as_of))
    rows = query_dicts(
        conn,
        """
        SELECT perf.capacity, perf.performance_on,
               COALESCE(SUM(s.quantity), 0) AS sold,
               MIN(s.sold_on) AS first_sale
        FROM performances perf
        LEFT JOIN ticket_sales s
          ON s.performance_id = perf.id AND s.status = 'confirmed'
        WHERE perf.id = ? GROUP BY perf.capacity, perf.performance_on
        """,
        (performance_id,),
    )
    if not rows:
        raise not_found("performance", performance_id)
    row = rows[0]
    sold, capacity = int(row["sold"]), int(row["capacity"])
    result: dict[str, Any] = {
        "performance_id": performance_id,
        "capacity": capacity,
        "sold": sold,
        "seats_left": max(capacity - sold, 0),
        "performance_on": row["performance_on"],
        "projected_sellout_on": None,
    }
    if sold >= capacity and capacity > 0:
        result["projected_sellout_on"] = day.isoformat()
    elif sold > 0 and row["first_sale"]:
        span = max((day - parse_date("first_sale", str(row["first_sale"]))).days, 1)
        pace = sold / span
        days_left = int((capacity - sold) / pace) + 1
        result["projected_sellout_on"] = (day + timedelta(days=days_left)).isoformat()
        result["seats_per_day_x10"] = int(pace * 10)
    return result


def repeat_buyer_rate(conn: Conn, *, since: str, until: str) -> dict[str, Any]:
    """Share of identified buyers who bought more than once."""
    start, end = window(since, until)
    rows = query_dicts(
        conn,
        """
        SELECT COUNT(*) AS buyers,
               COALESCE(SUM(orders > 1), 0) AS repeat_buyers,
               COALESCE(SUM(orders), 0) AS orders,
               COALESCE(SUM(revenue), 0) AS revenue_cents
        FROM (
            SELECT buyer_email, COUNT(*) AS orders,
                   SUM(total_cents) AS revenue
            FROM ticket_sales
            WHERE status = 'confirmed' AND buyer_email != ''
              AND sold_on BETWEEN ? AND ?
            GROUP BY buyer_email
        )
        """,
        (start, end),
    )
    result = dict(rows[0])
    result["repeat_bp"] = share_bp(int(result["repeat_buyers"]), int(result["buyers"]))
    return result


_WEEKDAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")


def weekday_demand(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Seats sold by performance weekday, strongest day first."""
    demand = query_dicts(
        conn,
        """
        SELECT CAST(strftime('%w', p.performance_on) AS INTEGER)
                   AS weekday_index,
               COUNT(DISTINCT p.id) AS performances,
               COALESCE(SUM(s.quantity), 0) AS seats_sold,
               COALESCE(SUM(s.total_cents), 0) AS revenue_cents
        FROM performances p
        LEFT JOIN ticket_sales s
          ON s.performance_id = p.id AND s.status = 'confirmed'
        WHERE p.performance_on BETWEEN ? AND ?
          AND p.status != 'cancelled'
        GROUP BY weekday_index ORDER BY seats_sold DESC, weekday_index
        """,
        window(since, until),
    )
    for entry in demand:
        entry["weekday"] = _WEEKDAYS[int(entry["weekday_index"])]
        entry["seats_per_show"] = int(entry["seats_sold"]) // max(int(entry["performances"]), 1)
    return demand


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
