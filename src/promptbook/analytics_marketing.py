"""Marketing analytics: campaign spend, attribution, press, assets."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import require_limit, share_bp
from promptbook.store import Conn, query_dicts


def campaign_return(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Spend versus attributed revenue per campaign."""
    rows = query_dicts(
        conn,
        """
        SELECT c.id AS campaign_id, c.code, c.name, c.status,
               c.budget_cents,
               COALESCE(SUM(s.amount_cents), 0) AS spent_cents,
               COALESCE(SUM(s.attributed_cents), 0) AS attributed_cents,
               COUNT(s.id) AS spend_lines
        FROM campaigns c
        LEFT JOIN campaign_spend s ON s.campaign_id = c.id
        GROUP BY c.id, c.code, c.name, c.status, c.budget_cents
        ORDER BY spent_cents DESC, c.code LIMIT ?
        """,
        (require_limit(limit),),
    )
    for row in rows:
        row["budget_used_bp"] = share_bp(int(row["spent_cents"]), int(row["budget_cents"]))
        row["return_bp"] = share_bp(int(row["attributed_cents"]), int(row["spent_cents"]))
    return rows
