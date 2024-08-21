"""Workforce analytics: contract horizon, cover, lateness, skills."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import (
    as_of_date,
    require_limit,
    share_bp,
    window,
    with_share,
    with_total_share,
)
from promptbook.errors import validation
from promptbook.store import Conn, query_dicts


def contract_expiry_horizon(
    conn: Conn, *, as_of: str, horizon_days: int = 60
) -> list[dict[str, Any]]:
    """Contracts ending inside a horizon, fees exposed per kind."""
    day = as_of_date(as_of)
    if isinstance(horizon_days, bool) or not 1 <= horizon_days <= 730:
        raise validation("horizon_invalid", "horizon_days must be 1..730")
    horizon = query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS contracts,
               COUNT(DISTINCT person_id) AS people,
               COALESCE(SUM(fee_cents), 0) AS fees_cents,
               MIN(ends_on) AS first_end, MAX(ends_on) AS last_end
        FROM contracts
        WHERE status IN ('signed', 'active')
          AND ends_on BETWEEN ? AND date(?, '+' || ? || ' days')
        GROUP BY kind ORDER BY fees_cents DESC, kind
        """,
        (day, day, horizon_days),
    )
    total = sum(int(row["fees_cents"]) for row in horizon)
    for row in horizon:
        row["fee_share_bp"] = share_bp(int(row["fees_cents"]), total)
    return horizon


def cover_depth_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Understudy cover: roles with a cover against roles without."""
    depth = query_dicts(
        conn,
        """
        SELECT p.title,
               COUNT(DISTINCT r.id) AS roles,
               COUNT(DISTINCT CASE WHEN c.is_cover = 1
                                   AND c.status = 'accepted'
