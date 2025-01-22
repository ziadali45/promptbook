"""Box-office analytics: capacity, pace, channels, refunds."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import (
    require_limit,
    share_bp,
    window,
    with_share,
    with_total_share,
)
from promptbook.store import Conn, query_dicts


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


def advance_sales_pace(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Daily confirmed sales pace: orders, seats, and revenue by day."""
    pace_start, pace_end = window(since, until)
    daily_sales = query_dicts(
        conn,
        """
        SELECT sold_on, COUNT(*) AS orders, SUM(quantity) AS seats,
               SUM(total_cents) AS revenue_cents,
               COUNT(DISTINCT performance_id) AS performances
        FROM ticket_sales
        WHERE status = 'confirmed' AND sold_on BETWEEN ? AND ?
        GROUP BY sold_on ORDER BY sold_on
        """,
        (pace_start, pace_end),
    )
    cumulative_sales = 0
    for sales_day in daily_sales:
        cumulative_sales += int(sales_day["revenue_cents"])
        sales_day["cumulative_cents"] = cumulative_sales
    return daily_sales


def venue_fill(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Seats offered, sold, and revenue per venue in a window."""
    venue_start, venue_end = window(since, until)
    venue_fills = query_dicts(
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
        (venue_start, venue_end),
    )
    for venue_fill_row in venue_fills:
        venue_fill_row["fill_bp"] = share_bp(
            int(venue_fill_row["seats_sold"]),
            int(venue_fill_row["seats_offered"]),
        )
    return venue_fills


def price_band_sales(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Confirmed sales grouped into ticket price bands."""
    band_start, band_end = window(since, until)
    price_bands = query_dicts(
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
        (band_start, band_end),
    )
    band_revenue = sum(int(price_band["revenue_cents"]) for price_band in price_bands)
    for price_band in price_bands:
        price_band["revenue_share_bp"] = share_bp(
            int(price_band["revenue_cents"]), band_revenue
        )
    return price_bands
