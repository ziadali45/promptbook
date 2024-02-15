"""Operations analytics: audit trail, actor roles, stale records."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp, window
from promptbook.store import Conn, query_dicts
from promptbook.validation import require_stale_days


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


def actor_role_coverage(conn: Conn) -> list[dict[str, Any]]:
    """Active actor-role grants per role, with holder counts."""
    coverage = query_dicts(
        conn,
        """
        SELECT role, COUNT(*) AS grants,
               COUNT(DISTINCT actor) AS holders,
               COUNT(DISTINCT granted_by) AS granters,
               SUM(active) AS active_grants
        FROM actor_roles GROUP BY role ORDER BY holders DESC, role
        """,
    )
    total = sum(int(row["holders"]) for row in coverage)
    for row in coverage:
        row["holder_share_bp"] = share_bp(int(row["holders"]), total)
    return coverage


def stale_draft_counts(conn: Conn, *, as_of: str, stale_days: int = 30) -> list[dict[str, Any]]:
    """Draft records untouched for at least stale_days, per family."""
    day = as_of_date(as_of)
    stale_days = require_stale_days(stale_days, 1, 3650)
    families = (
        ("invoices", "status = 'draft'"),
        ("bills", "status = 'received'"),
        ("grants", "status = 'draft'"),
        ("campaigns", "status = 'planned'"),
        ("assets", "status = 'draft'"),
    )
    report: list[dict[str, Any]] = []
    for table, condition in families:
        rows = query_dicts(
            conn,
            f"""
            SELECT COUNT(*) AS stale, MIN(updated_at) AS oldest
            FROM {table}
            WHERE {condition}
              AND substr(updated_at, 1, 10) <= date(?, '-' || ? || ' days')
            """,
            (day, stale_days),
        )
        report.append({"family": table, **rows[0]})
    return report
