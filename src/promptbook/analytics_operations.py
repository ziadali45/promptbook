"""Operations analytics: audit trail, actor roles, stale records."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp, window, with_total_share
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


def company_dashboard(conn: Conn, *, as_of: str) -> dict[str, Any]:
    """One-screen company snapshot: shows, sales, cash, and risks."""
    day = as_of_date(as_of)
    rows = query_dicts(
        conn,
        """
        SELECT
          (SELECT COUNT(*) FROM productions
           WHERE active = 1 AND status != 'closed') AS open_productions,
          (SELECT COUNT(*) FROM performances
           WHERE performance_on >= ? AND status != 'cancelled')
              AS upcoming_performances,
          (SELECT COALESCE(SUM(total_cents), 0) FROM ticket_sales
           WHERE status = 'confirmed') AS ticket_revenue_cents,
          (SELECT COALESCE(SUM(amount_cents - paid_cents), 0) FROM invoices
           WHERE status IN ('sent', 'part_paid')) AS receivables_cents,
          (SELECT COALESCE(SUM(amount_cents - paid_cents), 0) FROM bills
           WHERE status IN ('approved', 'part_paid')) AS payables_cents,
          (SELECT COUNT(*) FROM risks WHERE status = 'open') AS open_risks,
          (SELECT COUNT(*) FROM action_items
           WHERE status IN ('open', 'in_progress', 'blocked')
             AND due_on IS NOT NULL AND due_on < ?) AS overdue_actions
        """,
        (day, day),
    )
    dashboard = dict(rows[0])
    dashboard["as_of"] = day
    dashboard["net_receivables_cents"] = int(dashboard["receivables_cents"]) - int(
        dashboard["payables_cents"]
    )
    return dashboard


def audit_action_mix(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """What kinds of change dominate the audit trail in a window."""
    mix = query_dicts(
        conn,
        """
        SELECT action, COUNT(*) AS events,
               COUNT(DISTINCT actor) AS actors,
               COUNT(DISTINCT entity || ':' || entity_id) AS records
        FROM audit_log
        WHERE substr(created_at, 1, 10) BETWEEN ? AND ?
        GROUP BY action ORDER BY events DESC, action
        """,
        window(since, until),
    )
    total_events = sum(int(kind["events"]) for kind in mix)
    for kind in mix:
        kind["event_share_bp"] = share_bp(int(kind["events"]), total_events)
    return mix


def audit_daily_volume(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Audit events per day, busiest day first."""
    volume = query_dicts(
        conn,
        """
        SELECT substr(created_at, 1, 10) AS day,
               COUNT(*) AS events,
               COUNT(DISTINCT actor) AS actors,
               COUNT(DISTINCT entity) AS entities
        FROM audit_log
        WHERE substr(created_at, 1, 10) BETWEEN ? AND ?
        GROUP BY day ORDER BY events DESC, day
        """,
        window(since, until),
    )
    return with_total_share(volume, "event_share_bp", "events")
