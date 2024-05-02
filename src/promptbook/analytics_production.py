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
    day = as_of_date(as_of)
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
        (day,),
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
    for show in progress:
        live = int(show["scenes"]) - int(show["cut_scenes"])
        show["staged_bp"] = share_bp(int(show["staged"]), live)
    return progress


def action_item_ageing(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Open action items per production, split by overdue age band."""
    day = as_of_date(as_of)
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
        (day, day),
    )
    for show in ageing:
        show["overdue_bp"] = share_bp(int(show["overdue"]), int(show["open_items"]))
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
    for show in coverage:
        show["cast_bp"] = share_bp(int(show["cast_roles"]), int(show["roles"]))
        show["uncast_roles"] = int(show["roles"]) - int(show["cast_roles"])
    return coverage


def decision_activity(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Decision-log volume per production and decision maker."""
    start, end = window(since, until)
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
        (start, end),
    )
    for row in decisions:
        row["rationale_bp"] = share_bp(int(row["with_rationale"]), int(row["decisions"]))
    return decisions


def budget_forecast(conn: Conn, production_id: int, *, as_of: str) -> dict[str, Any]:
    """Projected final budget spend from committed plus actual burn."""
    day = as_of_date(as_of)
    rows = query_dicts(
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
    if not rows:
        raise not_found("production", production_id)
    row = rows[0]
    planned = int(row["planned_cents"])
    forecast = max(int(row["actual_cents"]), int(row["committed_cents"]))
    return {
        "production_id": production_id,
        "title": row["title"],
        "as_of": day,
        "planned_cents": planned,
        "forecast_cents": forecast,
        "variance_cents": planned - forecast,
        "forecast_bp": share_bp(forecast, planned),
    }


def rights_royalty_exposure(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Live rights licences: royalty rate and advance still at risk."""
    licences = query_dicts(
        conn,
        """
        SELECT p.title, r.rights_holder, r.territory, r.royalty_bp,
               r.advance_cents, r.ends_on,
               CAST(julianday(r.ends_on) - julianday(?) AS INTEGER)
                   AS days_remaining
        FROM rights_licences r
        JOIN productions p ON p.id = r.production_id
        WHERE r.status IN ('signed', 'active') AND r.ends_on >= ?
        ORDER BY r.ends_on, p.title
        """,
        (as_of_date(as_of), as_of_date(as_of)),
    )
    for licence in licences:
        licence["expiring_soon"] = int(licence["days_remaining"]) <= 90
    return licences


def rehearsal_focus_mix(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Rehearsal hours by declared focus inside a window."""
    focuses = query_dicts(
        conn,
        """
        SELECT COALESCE(NULLIF(focus, ''), 'unspecified') AS focus,
               COUNT(*) AS rehearsals,
               COUNT(DISTINCT production_id) AS productions
        FROM rehearsals
        WHERE rehearsal_on BETWEEN ? AND ?
        GROUP BY focus ORDER BY rehearsals DESC, focus
        """,
        window(since, until),
    )
    total_calls = sum(int(focus["rehearsals"]) for focus in focuses)
    for focus in focuses:
        focus["share_bp"] = share_bp(int(focus["rehearsals"]), total_calls)
    return focuses


def budget_category_burn(conn: Conn) -> list[dict[str, Any]]:
    """Planned versus actual spend per budget category, all shows."""
    categories = query_dicts(
        conn,
        """
        SELECT category, COUNT(*) AS lines,
               COUNT(DISTINCT production_id) AS productions,
               COALESCE(SUM(planned_cents), 0) AS planned_cents,
               COALESCE(SUM(committed_cents), 0) AS committed_cents,
               COALESCE(SUM(actual_cents), 0) AS actual_cents
        FROM budget_lines
        WHERE status IN ('approved', 'frozen')
        GROUP BY category ORDER BY actual_cents DESC, category
        """,
    )
    for category in categories:
        category["burn_bp"] = share_bp(
            int(category["actual_cents"]), int(category["planned_cents"])
        )
        category["overspent"] = int(category["actual_cents"]) > int(category["planned_cents"])
    return categories


def scene_running_time(conn: Conn) -> list[dict[str, Any]]:
    """Estimated running time per production from its scenes."""
    timings = query_dicts(
        conn,
        """
        SELECT p.title, COUNT(*) AS scenes,
               COALESCE(SUM(s.estimated_minutes), 0) AS estimated_minutes,
               SUM(s.status = 'cut') AS cut_scenes,
               SUM(s.status = 'staged') AS staged_scenes
        FROM scenes s
        JOIN productions p ON p.id = s.production_id
        WHERE p.active = 1
        GROUP BY p.id, p.title ORDER BY estimated_minutes DESC, p.title
        """,
    )
    for timing in timings:
        timing["staged_bp"] = share_bp(int(timing["staged_scenes"] or 0), int(timing["scenes"]))
    return timings
