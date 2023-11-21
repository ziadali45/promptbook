"""Technical analytics: cues, equipment, safety, consumables."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.store import Conn, query_dicts


def cue_readiness(conn: Conn) -> list[dict[str, Any]]:
    """Cue completion share per production and cue kind."""
    rows = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title, c.kind,
               COUNT(*) AS cues,
               COALESCE(SUM(c.status = 'checked'), 0) AS ready_cues,
               COALESCE(SUM(c.status = 'draft'), 0) AS draft_cues
        FROM cues c JOIN productions p ON p.id = c.production_id
        WHERE p.active = 1
        GROUP BY p.id, p.title, c.kind
        ORDER BY p.title, c.kind
        """,
    )
    for row in rows:
        row["ready_bp"] = share_bp(int(row["ready_cues"]), int(row["cues"]))
    return rows
