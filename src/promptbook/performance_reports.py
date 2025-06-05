"""Performance reports: calendars and venue load.

Split from ``performances`` so scheduling rules stay in
one place and read-only calendar queries in another.
"""

from __future__ import annotations

from typing import Any

from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_window


def performances_between(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    parse_window(since, until)
    return query_dicts(
        conn,
        """
        SELECT pf.id AS performance_id,
               p.code AS production_code, p.title,
               v.code AS venue_code, v.name AS venue_name,
               pf.performance_on, pf.starts_at, pf.status,
               pf.capacity
        FROM performances pf
        JOIN productions p ON p.id = pf.production_id
        JOIN venues v ON v.id = pf.venue_id
        WHERE pf.performance_on BETWEEN ? AND ?
        ORDER BY pf.performance_on, pf.starts_at, p.code
        """,
        (since, until),
    )


def venue_load_by_month(conn: Conn) -> list[dict[str, Any]]:
    """Scheduled performances and seats offered per venue month."""
    return query_dicts(
        conn,
        """
        SELECT v.code AS venue_code,
               substr(pf.performance_on, 1, 7) AS month,
               COUNT(*) AS performances,
               SUM(pf.status = 'completed') AS completed,
               SUM(pf.status = 'cancelled') AS cancelled,
               SUM(CASE WHEN pf.status != 'cancelled'
                        THEN pf.capacity ELSE 0 END) AS seats_offered
        FROM performances pf
        JOIN venues v ON v.id = pf.venue_id
        GROUP BY v.code, month
        ORDER BY month, venue_code
        """,
    )
