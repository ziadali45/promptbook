"""Audience analytics: patrons, memberships, surveys, access."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp
from promptbook.store import Conn, query_dicts


def membership_by_tier(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Active memberships and fee income per tier on a date."""
    day = as_of_date(as_of)
    rows = query_dicts(
        conn,
        """
        SELECT tier, COUNT(*) AS members,
               SUM(fee_cents) AS fees_cents,
               SUM(CASE WHEN ends_on <= date(?, '+30 days')
                        THEN 1 ELSE 0 END) AS expiring_soon
        FROM memberships
        WHERE status = 'active' AND starts_on <= ? AND ends_on >= ?
        GROUP BY tier ORDER BY members DESC, tier
        """,
        (day, day, day),
    )
    total = sum(int(row["members"]) for row in rows)
    for row in rows:
        row["member_share_bp"] = share_bp(int(row["members"]), total)
    return rows
