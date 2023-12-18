"""Touring analytics: stops, guarantees, travel, lodging, freight."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import require_limit, share_bp
from promptbook.store import Conn, query_dicts


def tour_stop_economics(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Guarantee versus box-office outcome per tour stop."""
    rows = query_dicts(
        conn,
        """
        SELECT t.code AS tour_code, s.id AS stop_id, s.city,
               s.arrives_on, s.departs_on, s.status,
               COALESCE(s.guarantee_cents, 0) AS guarantee_cents,
               COALESCE(s.box_office_cents, 0) AS box_office_cents,
               s.split_bp
        FROM tour_stops s JOIN tours t ON t.id = s.tour_id
        ORDER BY s.arrives_on, t.code LIMIT ?
        """,
        (require_limit(limit),),
    )
    for row in rows:
        split = int(row["box_office_cents"]) * int(row["split_bp"]) // 10000
        row["company_share_cents"] = max(int(row["guarantee_cents"]), split)
        row["guarantee_bp"] = share_bp(int(row["guarantee_cents"]), int(row["box_office_cents"]))
    return rows
