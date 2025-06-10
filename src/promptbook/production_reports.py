"""Production reports: opening windows and status counts.

Split from ``productions`` so the register module keeps
only lifecycle rules; these read-only reports share the
same table but none of its mutation guards.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import with_share
from promptbook.reporting import grouped_count
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_window


def opening_between(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    parse_window(since, until)
    return query_dicts(
        conn,
        """
        SELECT id AS production_id, code, title, status, opens_on,
               closes_on
        FROM productions
        WHERE active = 1 AND opens_on BETWEEN ? AND ?
        ORDER BY opens_on, code
        """,
        (since, until),
    )


def status_summary(conn: Conn) -> list[dict[str, Any]]:
    return grouped_count(conn, "productions", "status", "productions")


def readiness_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Readiness completion share per active production."""
    readiness = query_dicts(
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
    return with_share(readiness, "ready_bp", "done_items", "items")
