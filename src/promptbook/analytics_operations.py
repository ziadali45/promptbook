"""Operations analytics: audit trail, actor roles, stale records."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import share_bp, window
from promptbook.store import Conn, query_dicts


def audit_by_actor(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Mutation volume per actor and entity family in a window."""
    start, end = window(since, until)
    activity = query_dicts(
        conn,
        """
        SELECT actor, entity, COUNT(*) AS events,
               COUNT(DISTINCT entity_id) AS records_touched,
               MIN(created_at) AS first_event, MAX(created_at) AS last_event
        FROM audit_log
        WHERE substr(created_at, 1, 10) BETWEEN ? AND ?
        GROUP BY actor, entity ORDER BY events DESC, actor, entity
        """,
        (start, end),
    )
    total = sum(int(row["events"]) for row in activity)
    for row in activity:
        row["event_share_bp"] = share_bp(int(row["events"]), total)
    return activity
