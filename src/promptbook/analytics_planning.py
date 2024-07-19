"""Planning analytics: rights, rehearsal focus, budgets, scenes."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp, window
from promptbook.store import Conn, query_dicts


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
