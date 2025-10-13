"""Production reports: opening windows and status counts.

Split from ``productions`` so the register module keeps
only lifecycle rules; these read-only reports share the
same table but none of its mutation guards.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp, with_share
from promptbook.errors import not_found
from promptbook.reporting import grouped_count
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_date, parse_window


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
        casting_show["uncast_roles"] = int(casting_show["roles"]) - int(casting_show["cast_roles"])
    return coverage


def season_load(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Productions, performances, and rehearsals per month.

    A season view for the board: months with two openings
    and a full rehearsal schedule are where the company
    breaks, so the three counts sit side by side.
    """
    parse_window(since, until)
    return query_dicts(
        conn,
        """
        SELECT month,
               SUM(kind = 'opening') AS openings,
               SUM(kind = 'performance') AS performances,
               SUM(kind = 'rehearsal') AS rehearsals
        FROM (
            SELECT substr(opens_on, 1, 7) AS month, 'opening' AS kind
            FROM productions
            WHERE opens_on BETWEEN ? AND ?
            UNION ALL
            SELECT substr(performance_on, 1, 7), 'performance'
            FROM performances
            WHERE performance_on BETWEEN ? AND ? AND status != 'cancelled'
            UNION ALL
            SELECT substr(rehearsal_on, 1, 7), 'rehearsal'
            FROM rehearsals
            WHERE rehearsal_on BETWEEN ? AND ?
        )
        GROUP BY month
        ORDER BY month
        """,
        (since, until, since, until, since, until),
    )


def company_size(conn: Conn, production_id: int) -> dict[str, Any]:
    """Cast, covers, and uncast roles for one production.

    A role with only a cover is not cast; the counts
    keep principals and covers apart so understudy
    depth is visible rather than inflating the company.
    """
    row = conn.execute(
        """
        SELECT COUNT(DISTINCT r.id) AS roles,
               COUNT(DISTINCT CASE WHEN c.is_cover = 0
                                    AND c.status = 'confirmed'
                                   THEN c.person_id END) AS principals,
               COUNT(DISTINCT CASE WHEN c.is_cover = 1
                                    AND c.status = 'confirmed'
                                   THEN c.person_id END) AS covers,
               COUNT(DISTINCT r.id)
                 - COUNT(DISTINCT CASE WHEN c.is_cover = 0
                                        AND c.status = 'confirmed'
                                       THEN r.id END) AS roles_unconfirmed
        FROM roles r
        LEFT JOIN castings c ON c.role_id = r.id
        WHERE r.production_id = ?
        """,
        (production_id,),
    ).fetchone()
    return {
        "production_id": production_id,
        "roles": int(row[0]),
        "principals": int(row[1]),
        "covers": int(row[2]),
        "roles_unconfirmed": int(row[3]),
    }


def playwright_summary(conn: Conn) -> list[dict[str, Any]]:
    """Productions per playwright, with run status mix.

    Blank playwrights group under an empty name rather
    than disappearing, so devised work is still counted.
    """
    return query_dicts(
        conn,
        """
        SELECT playwright, COUNT(*) AS productions,
               SUM(status = 'running') AS running,
               SUM(status = 'closed') AS closed,
               MIN(opens_on) AS first_opening,
               MAX(closes_on) AS last_closing
        FROM productions
        WHERE active = 1
        GROUP BY playwright
        ORDER BY productions DESC, playwright
        """,
    )


def run_length_distribution(conn: Conn) -> dict[str, Any]:
    """How long productions run, bucketed by weeks.

    Short runs and long runs need different marketing
    and staffing; the buckets make the season shape
    explicit instead of averaging it away.
    """
    rows = query_dicts(
        conn,
        """
        SELECT code, opens_on, closes_on FROM productions
        WHERE active = 1 AND opens_on IS NOT NULL AND closes_on IS NOT NULL
        ORDER BY opens_on, code
        """,
    )
    buckets = {"under_2_weeks": 0, "2_to_4_weeks": 0, "over_4_weeks": 0}
    lengths: list[int] = []
    for row in rows:
        opened = parse_date("opens_on", str(row["opens_on"]))
        closed = parse_date("closes_on", str(row["closes_on"]))
        days = (closed - opened).days + 1
        lengths.append(days)
        if days < 14:
            buckets["under_2_weeks"] += 1
        elif days <= 28:
            buckets["2_to_4_weeks"] += 1
        else:
            buckets["over_4_weeks"] += 1
    return {
        "productions": len(rows),
        "buckets": buckets,
        "shortest_days": min(lengths) if lengths else None,
        "longest_days": max(lengths) if lengths else None,
        "median_days": sorted(lengths)[len(lengths) // 2] if lengths else None,
    }


def overlapping_productions(conn: Conn) -> list[dict[str, Any]]:
    """Active productions whose runs overlap in the season.

    Overlap is not an error — repertory companies run
    shows in rotation — but casting and venue planning
    need the pairs named explicitly.
    """
    return query_dicts(
        conn,
        """
        SELECT a.code AS first_code, b.code AS second_code,
               a.opens_on AS first_opens, a.closes_on AS first_closes,
               b.opens_on AS second_opens, b.closes_on AS second_closes
        FROM productions a
        JOIN productions b ON b.id > a.id
          AND a.opens_on IS NOT NULL AND a.closes_on IS NOT NULL
          AND b.opens_on IS NOT NULL AND b.closes_on IS NOT NULL
          AND a.opens_on <= b.closes_on AND b.opens_on <= a.closes_on
        WHERE a.active = 1 AND b.active = 1
          AND a.status != 'closed' AND b.status != 'closed'
        ORDER BY a.opens_on, b.opens_on
        """,
    )


def production_health(conn: Conn, production_id: int, *, as_of: str) -> dict[str, Any]:
    """One-page health check across the core registers.

    Each signal is a count a producer can act on today:
    uncast roles, draft budget lines, overdue invoices,
    absent calls without reasons, and performances not
    yet on sale inside the next fortnight.
    """
    found = conn.execute("SELECT code FROM productions WHERE id = ?", (production_id,)).fetchone()
    if found is None:
        raise not_found("production", production_id)
    reference = parse_date("as_of", as_of)
    horizon = reference.fromordinal(reference.toordinal() + 14)
    checks = {
        "uncast_roles": (
            "SELECT COUNT(*) FROM roles r WHERE r.production_id = ?"
            " AND NOT EXISTS (SELECT 1 FROM castings c WHERE c.role_id = r.id"
            " AND c.is_cover = 0 AND c.status = 'confirmed')",
            (production_id,),
        ),
        "draft_budget_lines": (
            "SELECT COUNT(*) FROM budget_lines WHERE production_id = ? AND status = 'draft'",
            (production_id,),
        ),
        "overdue_invoices": (
            "SELECT COUNT(*) FROM invoices WHERE production_id = ?"
            " AND status IN ('sent', 'part_paid') AND due_on < ?",
            (production_id, reference.isoformat()),
        ),
        "unexplained_absences": (
            "SELECT COUNT(*) FROM rehearsal_calls c"
            " JOIN rehearsals r ON r.id = c.rehearsal_id"
            " WHERE r.production_id = ? AND c.status = 'absent'"
            " AND c.absence_reason = ''",
            (production_id,),
        ),
        "performances_not_on_sale": (
            "SELECT COUNT(*) FROM performances WHERE production_id = ?"
            " AND status = 'scheduled' AND performance_on BETWEEN ? AND ?",
            (production_id, reference.isoformat(), horizon.isoformat()),
        ),
    }
    signals = {
        name: int(conn.execute(sql, bound).fetchone()[0]) for name, (sql, bound) in checks.items()
    }
    return {
        "production_id": production_id,
        "code": found[0],
        "as_of": reference.isoformat(),
        "signals": signals,
        "attention_needed": sum(1 for value in signals.values() if value > 0),
    }
