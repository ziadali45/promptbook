"""Technical analytics: cues, equipment, safety, consumables."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp
from promptbook.store import Conn, query_dicts


def cue_readiness(conn: Conn) -> list[dict[str, Any]]:
    """Cue completion share per production and cue kind."""
    rows = query_dicts(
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
    for row in rows:
        row["ready_bp"] = share_bp(int(row["ready_cues"]), int(row["cues"]))
    return rows


def equipment_by_condition(conn: Conn) -> list[dict[str, Any]]:
    """Active equipment counts and share per condition and category."""
    rows = query_dicts(
        conn,
        """
        SELECT category, condition, COUNT(*) AS items,
               SUM(condition IN ('damaged', 'lost')) AS unavailable
        FROM equipment WHERE active = 1
        GROUP BY category, condition ORDER BY category, condition
        """,
    )
    total = sum(int(row["items"]) for row in rows)
    for row in rows:
        row["item_share_bp"] = share_bp(int(row["items"]), total)
    return rows


def safety_due_by_category(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Latest safety check per item, overdue share per category."""
    day = as_of_date(as_of)
    rows = query_dicts(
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
        (day,),
    )
    for row in rows:
        row["overdue_bp"] = share_bp(int(row["overdue"] or 0), int(row["items"]))
    return rows
