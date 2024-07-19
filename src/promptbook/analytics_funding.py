"""Funding analytics: donor retention, grants, ageing, disputes."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import share_bp, window, with_share
from promptbook.store import Conn, query_dicts


def donor_retention(conn: Conn, *, since: str, until: str) -> dict[str, Any]:
    """Donors active in a window who had also given before it."""
    start, end = window(since, until)
    rows = query_dicts(
        conn,
        """
        SELECT COUNT(DISTINCT donor_id) AS donors,
               COUNT(DISTINCT CASE WHEN donor_id IN (
                   SELECT donor_id FROM donations
                   WHERE status = 'received' AND donated_on < ?
               ) THEN donor_id END) AS returning_donors,
               COALESCE(SUM(amount_cents), 0) AS received_cents
        FROM donations
        WHERE status = 'received' AND donated_on BETWEEN ? AND ?
        """,
        (start, start, end),
    )
    result = dict(rows[0])
    result["retention_bp"] = share_bp(int(result["returning_donors"]), int(result["donors"]))
    result["new_donors"] = int(result["donors"]) - int(result["returning_donors"])
    return result


def grant_restriction_mix(conn: Conn) -> list[dict[str, Any]]:
    """Awarded grant money split by restriction, received vs pending."""
    buckets = query_dicts(
        conn,
        """
        SELECT restricted, COUNT(*) AS grants,
               COALESCE(SUM(amount_cents), 0) AS awarded_cents,
               COALESCE(SUM(received_cents), 0) AS received_cents,
               COALESCE(SUM(amount_cents - received_cents), 0)
                   AS pending_cents
        FROM grants
        WHERE status IN ('awarded', 'receiving')
        GROUP BY restricted ORDER BY restricted DESC
        """,
    )
    return with_share(buckets, "received_bp", "received_cents", "awarded_cents")
