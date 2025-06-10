"""Box-office channel and complimentary-seat reports.

Split from the sales analytics so channel mix and comp
share live beside the ticketing rules they summarise.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import share_bp, window, with_total_share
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
