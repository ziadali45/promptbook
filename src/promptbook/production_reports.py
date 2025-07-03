"""Production reports: opening windows and status counts.

Split from ``productions`` so the register module keeps
only lifecycle rules; these read-only reports share the
same table but none of its mutation guards.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, with_share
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


def milestone_health(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Milestone outcomes per production, with overdue pending count."""
    milestone_day = as_of_date(as_of)
    health = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title, COUNT(m.id) AS milestones,
               COALESCE(SUM(m.status = 'reached'), 0) AS reached,
               COALESCE(SUM(m.status = 'missed'), 0) AS missed,
               COALESCE(SUM(m.status = 'pending' AND m.due_on < ?), 0) AS overdue
        FROM productions p
        LEFT JOIN milestones m ON m.production_id = p.id
        WHERE p.active = 1 AND p.status != 'closed'
        GROUP BY p.id, p.title ORDER BY overdue DESC, p.title
        """,
        (milestone_day,),
    )
    return with_share(health, "reached_bp", "reached", "milestones")
