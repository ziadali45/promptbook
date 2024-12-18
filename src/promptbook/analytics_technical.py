"""Technical analytics: cues, equipment, safety, consumables."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import (
    as_of_date,
    share_bp,
    window,
    with_share,
    with_total_share,
)
from promptbook.store import Conn, query_dicts


def cue_readiness(conn: Conn) -> list[dict[str, Any]]:
    """Cue completion share per production and cue kind."""
    cue_rows = query_dicts(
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
    return with_share(cue_rows, "ready_bp", "ready_cues", "cues")


def equipment_by_condition(conn: Conn) -> list[dict[str, Any]]:
    """Active equipment counts and share per condition and category."""
    condition_rows = query_dicts(
        conn,
        """
        SELECT category, condition, COUNT(*) AS items,
               SUM(condition IN ('damaged', 'lost')) AS unavailable
        FROM equipment WHERE active = 1
        GROUP BY category, condition ORDER BY category, condition
        """,
    )
    return with_total_share(condition_rows, "item_share_bp", "items")


def safety_due_by_category(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Latest safety check per item, overdue share per category."""
    safety_day = as_of_date(as_of)
    safety_rows = query_dicts(
        conn,
        """
        SELECT e.category, COUNT(*) AS items,
               SUM(latest.next_due_on IS NOT NULL
                   AND latest.next_due_on < ?) AS overdue,
               SUM(latest.id IS NULL) AS never_checked,
               MIN(latest.next_due_on) AS next_due
        FROM equipment e
        LEFT JOIN safety_checks latest ON latest.id = (
            SELECT id FROM safety_checks
            WHERE equipment_id = e.id
            ORDER BY checked_on DESC, id DESC LIMIT 1
        )
        WHERE e.active = 1
        GROUP BY e.category ORDER BY overdue DESC, e.category
        """,
        (safety_day,),
    )
    return with_share(safety_rows, "overdue_bp", "overdue", "items")


def house_counts_by_production(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Filed show-report house counts against capacity per production."""
    house_start, house_end = window(since, until)
    house_rows = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title, COUNT(r.id) AS reports,
               SUM(r.house_count) AS house_total,
               SUM(perf.capacity) AS capacity_total,
               MAX(r.house_count) AS fullest_house
        FROM show_reports r
        JOIN performances perf ON perf.id = r.performance_id
        JOIN productions p ON p.id = perf.production_id
        WHERE r.status = 'filed'
          AND perf.performance_on BETWEEN ? AND ?
        GROUP BY p.id, p.title ORDER BY house_total DESC, p.title
        """,
        (house_start, house_end),
    )
    return with_share(house_rows, "house_bp", "house_total", "capacity_total")


def set_piece_progress(conn: Conn) -> list[dict[str, Any]]:
    """Set build progress per production, from planned to in use."""
    progress = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title, COUNT(s.id) AS pieces,
               COALESCE(SUM(s.status IN ('ready', 'in_use')), 0) AS usable,
               COALESCE(SUM(s.status = 'building'), 0) AS building,
               COALESCE(SUM(s.status = 'planned'), 0) AS planned
        FROM productions p
        LEFT JOIN set_pieces s ON s.production_id = p.id
        WHERE p.active = 1 AND p.status != 'closed'
        GROUP BY p.id, p.title ORDER BY p.title
        """,
    )
    for show in progress:
        show["usable_bp"] = share_bp(int(show["usable"]), int(show["pieces"]))
    return progress


def consumable_stock_health(conn: Conn) -> list[dict[str, Any]]:
    """Consumable stock against reorder levels, thinnest first."""
    stock = query_dicts(
        conn,
        """
        SELECT code, name, stock, reorder_level,
               stock - reorder_level AS headroom,
               CASE WHEN reorder_level > 0
                    THEN stock * 10000 / reorder_level ELSE 10000 END
                   AS cover_bp
        FROM consumables WHERE active = 1
        ORDER BY headroom, code
        """,
    )
    for item in stock:
        item["needs_reorder"] = int(item["stock"]) <= int(item["reorder_level"])
    return stock


def incident_rate(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """House incident counts and open share per kind in a window."""
    incident_start, incident_end = window(since, until)
    incident_rows = query_dicts(
        conn,
        """
        SELECT kind, severity, COUNT(*) AS incidents,
               SUM(status = 'open') AS open_incidents,
               SUM(status = 'closed') AS closed_incidents
        FROM house_incidents
        WHERE reported_on BETWEEN ? AND ?
        GROUP BY kind, severity ORDER BY incidents DESC, kind, severity
        """,
        (incident_start, incident_end),
    )
    incident_total = sum(int(incident_row["incidents"]) for incident_row in incident_rows)
    for incident_row in incident_rows:
        incident_row["incident_share_bp"] = share_bp(
            int(incident_row["incidents"]),
            incident_total,
        )
    return incident_rows


def risk_assessment_exposure(conn: Conn) -> list[dict[str, Any]]:
    """Approved risk-assessment exposure per production."""
    exposure = query_dicts(
        conn,
        """
        SELECT COALESCE(p.title, 'company-wide') AS scope,
               COUNT(r.id) AS assessments,
               COALESCE(SUM(r.likelihood * r.impact), 0) AS exposure,
               COALESCE(MAX(r.likelihood * r.impact), 0) AS worst_score,
               COALESCE(SUM(r.controls = ''), 0) AS without_controls
        FROM risk_assessments r
        LEFT JOIN productions p ON p.id = r.production_id
        WHERE r.status = 'approved'
        GROUP BY scope ORDER BY exposure DESC, scope
        """,
    )
    widest_exposure = max(
        (int(exposure_row["exposure"]) for exposure_row in exposure),
        default=0,
    )
    for exposure_row in exposure:
        exposure_row["exposure_bp"] = share_bp(
            int(exposure_row["exposure"]),
            widest_exposure,
        )
    return exposure


def safety_check_pass_rate(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Safety outcomes per equipment category inside a window."""
    outcomes = query_dicts(
        conn,
        """
        SELECT e.category, COUNT(*) AS checks,
               SUM(s.result = 'pass') AS passes,
               SUM(s.result = 'fail') AS fails,
               SUM(s.result = 'advisory') AS advisories
        FROM safety_checks s
        JOIN equipment e ON e.id = s.equipment_id
        WHERE s.checked_on BETWEEN ? AND ?
        GROUP BY e.category ORDER BY fails DESC, e.category
        """,
        window(since, until),
    )
    return with_share(outcomes, "pass_bp", "passes", "checks")


def consumable_reorder_urgency(conn: Conn) -> list[dict[str, Any]]:
    """Consumables at or below reorder level, emptiest first."""
    shortages = query_dicts(
        conn,
        """
        SELECT code, name, stock, reorder_level,
               reorder_level - stock AS shortfall
        FROM consumables
        WHERE active = 1 AND stock <= reorder_level
        ORDER BY stock, shortfall DESC, code
        """,
    )
    for item in shortages:
        item["empty"] = int(item["stock"]) == 0
        item["stock_bp"] = share_bp(int(item["stock"]), int(item["reorder_level"]) or 1)
    return shortages


def equipment_location_load(conn: Conn) -> list[dict[str, Any]]:
    """Equipment counts and poor-condition items per location."""
    locations = query_dicts(
        conn,
        """
        SELECT COALESCE(NULLIF(location, ''), 'unrecorded') AS location,
               COUNT(*) AS items,
               SUM(condition IN ('faulty', 'out_of_service')) AS attention,
               COUNT(DISTINCT category) AS categories
        FROM equipment WHERE active = 1
        GROUP BY location ORDER BY items DESC, location
        """,
    )
    return with_share(locations, "attention_bp", "attention", "items")
