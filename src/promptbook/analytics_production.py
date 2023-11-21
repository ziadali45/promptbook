"""Production analytics: readiness, milestones, risks, budgets."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.store import Conn, query_dicts


def readiness_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Readiness completion share per active production."""
    rows = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title, p.status,
               COUNT(r.id) AS items,
               COALESCE(SUM(r.status IN ('ready', 'waived')), 0) AS done_items,
               COALESCE(SUM(r.status = 'blocked'), 0) AS blocked_items
        FROM productions p
        LEFT JOIN readiness_items r ON r.production_id = p.id
        WHERE p.active = 1 AND p.status != 'closed'
        GROUP BY p.id, p.title, p.status
        ORDER BY blocked_items DESC, p.title
        """,
    )
    for row in rows:
        row["ready_bp"] = share_bp(int(row["done_items"]), int(row["items"]))
    return rows
