"""Season analytics: wigs, musicians, and later families."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import with_share
from promptbook.store import Conn, query_dicts


def wig_readiness_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Wearable share of wigs assigned to each production."""
    production_wigs = query_dicts(
        conn,
        """
        SELECT p.code AS production_code, p.title AS production_title,
               COUNT(w.id) AS wigs,
               SUM(w.status IN ('in_stock', 'in_use')) AS wearable,
               SUM(w.status IN ('cleaning', 'repair')) AS unavailable,
               SUM(w.cost_cents) AS cost_cents
        FROM productions p
        JOIN wig_stock w ON w.production_id = p.id
        WHERE w.status != 'retired'
        GROUP BY p.code, p.title
        ORDER BY unavailable DESC, production_code
        """,
    )
    return with_share(production_wigs, "wearable_bp", "wearable", "wigs")


def musician_exposure_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Confirmed musician fee exposure for each production."""
    production_players = query_dicts(
        conn,
        """
        SELECT p.code AS production_code, p.title AS production_title,
               COUNT(e.id) AS engagements,
               COUNT(DISTINCT e.person_id) AS players,
               SUM(e.fee_cents) AS fee_cents,
               SUM(e.paid_cents) AS paid_cents,
               SUM(e.fee_cents - e.paid_cents) AS outstanding_cents
        FROM productions p
        JOIN musician_engagements e ON e.production_id = p.id
        WHERE e.status IN ('confirmed', 'completed')
        GROUP BY p.code, p.title
        ORDER BY outstanding_cents DESC, production_code
        """,
    )
    return with_share(production_players, "paid_bp", "paid_cents", "fee_cents")
