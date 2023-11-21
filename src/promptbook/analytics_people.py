"""People analytics: attendance, workload, contracts, training."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import require_limit, share_bp, window
from promptbook.store import Conn, query_dicts


def attendance_by_person(
    conn: Conn, *, since: str, until: str, limit: int = 50
) -> list[dict[str, Any]]:
    """Call attendance share per person across rehearsals in a window."""
    start, end = window(since, until)
    rows = query_dicts(
        conn,
        """
        SELECT pe.id AS person_id, pe.name, COUNT(c.id) AS calls,
               COALESCE(SUM(c.status = 'attended'), 0) AS attended,
               COALESCE(SUM(c.status = 'absent'), 0) AS absent,
               COALESCE(SUM(c.status = 'late'), 0) AS late
        FROM people pe
        JOIN rehearsal_calls c ON c.person_id = pe.id
        JOIN rehearsals r ON r.id = c.rehearsal_id
        WHERE r.rehearsal_on BETWEEN ? AND ?
        GROUP BY pe.id, pe.name
        ORDER BY calls DESC, pe.name LIMIT ?
        """,
        (start, end, require_limit(limit)),
    )
    for row in rows:
        row["attendance_bp"] = share_bp(int(row["attended"]) + int(row["late"]), int(row["calls"]))
    return rows
