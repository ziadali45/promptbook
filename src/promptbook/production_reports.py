"""Production reports: opening windows and status counts.

Split from ``productions`` so the register module keeps
only lifecycle rules; these read-only reports share the
same table but none of its mutation guards.
"""

from __future__ import annotations

from typing import Any

from promptbook.reporting import grouped_count
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_window


def opening_between(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    parse_window(since, until)
    return query_dicts(
        conn,
        """
        SELECT id AS production_id, code, title, status, opens_on,
               closes_on
        FROM productions
        WHERE active = 1 AND opens_on BETWEEN ? AND ?
        ORDER BY opens_on, code
        """,
        (since, until),
    )


def status_summary(conn: Conn) -> list[dict[str, Any]]:
    return grouped_count(conn, "productions", "status", "productions")
