"""Company-operations analytics.

Cross-family reports over auditions, payroll, vouchers,
insurance, literary, workshops, storage, keys, and
sponsors, in the same basis-point style as the other
analytics modules.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import window, with_share
from promptbook.store import Conn, query_dicts


def audition_funnel(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Booked to seen to offered conversion per production."""
    start, end = window(since, until)
    funnel = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title,
               COUNT(a.id) AS booked,
               COALESCE(SUM(a.status = 'seen'), 0) AS seen,
               COALESCE(SUM(a.decision = 'offered'), 0) AS offered,
               COALESCE(SUM(a.decision = 'reserve'), 0) AS reserves,
               COALESCE(SUM(a.status = 'no_show'), 0) AS no_shows
        FROM productions p
        JOIN audition_sessions s ON s.production_id = p.id
        LEFT JOIN auditionees a ON a.session_id = s.id
        WHERE s.session_on BETWEEN ? AND ?
        GROUP BY p.id, p.title ORDER BY booked DESC, p.title
        """,
        (start, end),
    )
    return with_share(funnel, "seen_bp", "seen", "booked")
