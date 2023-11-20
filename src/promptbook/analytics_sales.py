"""Box-office analytics: capacity, pace, channels, refunds."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import share_bp, window
from promptbook.store import Conn, query_dicts


def capacity_by_production(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Seats offered, sold, and fill share per production in a window."""
    start, end = window(since, until)
    rows = query_dicts(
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
        (start, end),
    )
    for row in rows:
        row["fill_bp"] = share_bp(int(row["seats_sold"]), int(row["seats_offered"]))
    return rows
