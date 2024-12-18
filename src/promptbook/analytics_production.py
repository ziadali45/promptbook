"""Production analytics: readiness, milestones, risks, budgets."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp, window, with_share
from promptbook.errors import not_found
from promptbook.store import Conn, query_dicts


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


def budget_burn_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Planned, committed, and actual budget burn per production."""
    burns = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title,
               COALESCE(SUM(b.planned_cents), 0) AS planned_cents,
               COALESCE(SUM(b.committed_cents), 0) AS committed_cents,
               COALESCE(SUM(b.actual_cents), 0) AS actual_cents,
               COUNT(b.id) AS budget_lines
        FROM productions p
        LEFT JOIN budget_lines b ON b.production_id = p.id
        WHERE p.active = 1 AND p.status != 'closed'
        GROUP BY p.id, p.title ORDER BY actual_cents DESC, p.title
        """,
    )
    for burn in burns:
        burn["burn_bp"] = share_bp(int(burn["actual_cents"]), int(burn["planned_cents"]))
        burn["remaining_cents"] = int(burn["planned_cents"]) - int(burn["actual_cents"])
    return burns


def risk_exposure_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Open risk count and likelihood-impact exposure per production."""
    exposures = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title,
               COUNT(r.id) AS open_risks,
               COALESCE(SUM(r.likelihood * r.impact), 0) AS exposure,
               COALESCE(MAX(r.likelihood * r.impact), 0) AS worst_score,
               COALESCE(SUM(r.owner_id IS NULL), 0) AS unowned
        FROM productions p
        LEFT JOIN risks r ON r.production_id = p.id AND r.status = 'open'
        WHERE p.active = 1 AND p.status != 'closed'
        GROUP BY p.id, p.title ORDER BY exposure DESC, p.title
        """,
    )
    widest_exposure = max((int(entry["exposure"]) for entry in exposures), default=0)
    for entry in exposures:
        entry["exposure_bp"] = share_bp(int(entry["exposure"]), widest_exposure)
    return exposures


def scene_progress(conn: Conn) -> list[dict[str, Any]]:
    """Scene staging progress and estimated running time per show."""
    progress = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title, COUNT(s.id) AS scenes,
               COALESCE(SUM(s.status = 'staged'), 0) AS staged,
               COALESCE(SUM(s.status = 'cut'), 0) AS cut_scenes,
               COALESCE(SUM(s.estimated_minutes), 0) AS estimated_minutes
        FROM productions p
        LEFT JOIN scenes s ON s.production_id = p.id
        WHERE p.active = 1 AND p.status != 'closed'
        GROUP BY p.id, p.title ORDER BY p.title
        """,
    )
    for scene_show in progress:
        live_scenes = int(scene_show["scenes"]) - int(scene_show["cut_scenes"])
        scene_show["staged_bp"] = share_bp(int(scene_show["staged"]), live_scenes)
    return progress


def action_item_ageing(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Open action items per production, split by overdue age band."""
    ageing_day = as_of_date(as_of)
    ageing = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title, COUNT(a.id) AS open_items,
               COALESCE(SUM(a.due_on IS NOT NULL AND a.due_on < ?), 0)
                   AS overdue,
               COALESCE(SUM(a.due_on < date(?, '-30 days')), 0) AS stale,
               COALESCE(SUM(a.priority = 'high'), 0) AS high_priority,
               COALESCE(SUM(a.owner_id IS NULL), 0) AS unowned
        FROM productions p
        LEFT JOIN action_items a
          ON a.production_id = p.id
         AND a.status IN ('open', 'in_progress', 'blocked')
        WHERE p.active = 1 AND p.status != 'closed'
        GROUP BY p.id, p.title ORDER BY stale DESC, p.title
        """,
        (ageing_day, ageing_day),
    )
    for ageing_show in ageing:
        ageing_show["overdue_bp"] = share_bp(
            int(ageing_show["overdue"]),
            int(ageing_show["open_items"]),
        )
    return ageing


def casting_coverage(conn: Conn) -> list[dict[str, Any]]:
    """Principal and supporting role coverage per production."""
    coverage = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title,
               COUNT(DISTINCT r.id) AS roles,
               COUNT(DISTINCT CASE WHEN c.status = 'accepted'
                                   THEN r.id END) AS cast_roles,
               COUNT(DISTINCT CASE WHEN r.kind = 'principal'
                                   THEN r.id END) AS principal_roles,
               COALESCE(SUM(c.is_cover AND c.status = 'accepted'), 0)
                   AS accepted_covers
        FROM productions p
        LEFT JOIN roles r ON r.production_id = p.id AND r.active = 1
        LEFT JOIN castings c ON c.role_id = r.id
        WHERE p.active = 1 AND p.status != 'closed'
        GROUP BY p.id, p.title ORDER BY p.title
        """,
    )
    for casting_show in coverage:
        casting_show["cast_bp"] = share_bp(
            int(casting_show["cast_roles"]),
            int(casting_show["roles"]),
        )
        casting_show["uncast_roles"] = int(casting_show["roles"]) - int(
            casting_show["cast_roles"]
        )
    return coverage


def decision_activity(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Decision-log volume per production and decision maker."""
    decision_start, decision_end = window(since, until)
    decisions = query_dicts(
        conn,
        """
        SELECT p.title, d.decided_by, COUNT(*) AS decisions,
               MIN(d.decided_on) AS first_decision,
               MAX(d.decided_on) AS last_decision,
               SUM(d.rationale != '') AS with_rationale
        FROM decisions d JOIN productions p ON p.id = d.production_id
        WHERE d.decided_on BETWEEN ? AND ?
        GROUP BY p.title, d.decided_by
        ORDER BY decisions DESC, p.title, d.decided_by
        """,
        (decision_start, decision_end),
    )
    for decision_row in decisions:
        decision_row["rationale_bp"] = share_bp(
            int(decision_row["with_rationale"]),
            int(decision_row["decisions"]),
        )
    return decisions


def budget_forecast(conn: Conn, production_id: int, *, as_of: str) -> dict[str, Any]:
    """Projected final budget spend from committed plus actual burn."""
    forecast_day = as_of_date(as_of)
    forecast_rows = query_dicts(
        conn,
        """
        SELECT p.title, p.opens_on,
               COALESCE(SUM(b.planned_cents), 0) AS planned_cents,
               COALESCE(SUM(b.committed_cents), 0) AS committed_cents,
               COALESCE(SUM(b.actual_cents), 0) AS actual_cents
        FROM productions p
        LEFT JOIN budget_lines b ON b.production_id = p.id
        WHERE p.id = ? GROUP BY p.title, p.opens_on
        """,
        (production_id,),
    )
    if not forecast_rows:
        raise not_found("production", production_id)
    forecast_row = forecast_rows[0]
    planned = int(forecast_row["planned_cents"])
    forecast = max(int(forecast_row["actual_cents"]), int(forecast_row["committed_cents"]))
    return {
        "production_id": production_id,
        "title": forecast_row["title"],
        "as_of": forecast_day,
        "planned_cents": planned,
        "forecast_cents": forecast,
        "variance_cents": planned - forecast,
        "forecast_bp": share_bp(forecast, planned),
    }
