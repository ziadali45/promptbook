"""Box-office forecasts and buyer behaviour analytics.

Split from the sales analytics module: pace, sellout
projection, repeat buyers, weekday demand, and comp share
answer forward-looking questions, while the sales module
reports what already sold.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from promptbook.analytics_common import as_of_date, share_bp, window
from promptbook.errors import not_found
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_date


def sellout_forecast(conn: Conn, performance_id: int, *, as_of: str) -> dict[str, Any]:
    """Projected sellout date from the recent confirmed sales pace."""
    forecast_day = parse_date("as_of", as_of_date(as_of))
    forecast_rows = query_dicts(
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
    if not forecast_rows:
        raise not_found("performance", performance_id)
    forecast_row = forecast_rows[0]
    sold_seats = int(forecast_row["sold"])
    house_capacity = int(forecast_row["capacity"])
    forecast: dict[str, Any] = {
        "performance_id": performance_id,
        "capacity": house_capacity,
        "sold": sold_seats,
        "seats_left": max(house_capacity - sold_seats, 0),
        "performance_on": forecast_row["performance_on"],
        "projected_sellout_on": None,
    }
    if sold_seats >= house_capacity and house_capacity > 0:
        forecast["projected_sellout_on"] = forecast_day.isoformat()
    elif sold_seats > 0 and forecast_row["first_sale"]:
        sales_span = max(
            (forecast_day - parse_date("first_sale", str(forecast_row["first_sale"]))).days,
            1,
        )
        daily_pace = sold_seats / sales_span
        sellout_days = int((house_capacity - sold_seats) / daily_pace) + 1
        forecast["projected_sellout_on"] = (
            forecast_day + timedelta(days=sellout_days)
        ).isoformat()
        forecast["seats_per_day_x10"] = int(daily_pace * 10)
    return forecast


def repeat_buyer_rate(conn: Conn, *, since: str, until: str) -> dict[str, Any]:
    """Share of identified buyers who bought more than once."""
    buyer_start, buyer_end = window(since, until)
    buyer_rows = query_dicts(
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
        (buyer_start, buyer_end),
    )
    buyer_result = dict(buyer_rows[0])
    buyer_result["repeat_bp"] = share_bp(
        int(buyer_result["repeat_buyers"]), int(buyer_result["buyers"])
    )
    return buyer_result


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
