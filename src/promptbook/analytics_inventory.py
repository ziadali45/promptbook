"""Inventory analytics: props, costumes, fittings, shortages."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.store import Conn, query_dicts


def prop_utilisation(conn: Conn) -> list[dict[str, Any]]:
    """Owned versus committed prop quantity per category."""
    rows = query_dicts(
        conn,
        """
        SELECT p.category, COUNT(DISTINCT p.id) AS prop_kinds,
               SUM(p.quantity) AS owned,
               COALESCE(SUM(live.quantity), 0) AS committed,
               SUM(p.condition IN ('damaged', 'lost')) AS unavailable_kinds
        FROM props p
        LEFT JOIN (
            SELECT prop_id, SUM(quantity) AS quantity
            FROM prop_assignments
            WHERE status IN ('reserved', 'checked_out')
            GROUP BY prop_id
        ) live ON live.prop_id = p.id
        WHERE p.active = 1
        GROUP BY p.category ORDER BY committed DESC, p.category
        """,
    )
    for row in rows:
        row["utilisation_bp"] = share_bp(int(row["committed"]), int(row["owned"]))
        row["free"] = int(row["owned"]) - int(row["committed"])
    return rows


def costume_cleaning_pipeline(conn: Conn) -> list[dict[str, Any]]:
    """Costume counts per cleaning state, with value tied up in laundry."""
    rows = query_dicts(
        conn,
        """
        SELECT cleaning_state, COUNT(*) AS costumes,
               COALESCE(SUM(cost_cents), 0) AS value_cents,
               SUM(condition IN ('damaged', 'lost')) AS unavailable
        FROM costumes WHERE active = 1
        GROUP BY cleaning_state ORDER BY costumes DESC, cleaning_state
        """,
    )
    total = sum(int(row["costumes"]) for row in rows)
    for row in rows:
        row["costume_share_bp"] = share_bp(int(row["costumes"]), total)
    return rows
