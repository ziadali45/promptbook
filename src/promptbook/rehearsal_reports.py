"""Rehearsal reports: follow-ups and focus.

Split from ``rehearsals`` so scheduling rules and the
reports company management reads stay separately
readable.
"""

from __future__ import annotations

from typing import Any

from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_date


def absence_followups(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Absent calls with no reason recorded, oldest first.

    Company management chases these before the next
    call; an excused absence already carries its reason
    and never appears here.
    """
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT c.id AS call_id, p.code AS person_code, p.name AS person_name,
               r.rehearsal_on, r.starts_at, r.focus
        FROM rehearsal_calls c
        JOIN rehearsals r ON r.id = c.rehearsal_id
        JOIN people p ON p.id = c.person_id
        WHERE r.production_id = ? AND c.status = 'absent'
          AND c.absence_reason = ''
        ORDER BY r.rehearsal_on, p.name
        """,
        (production_id,),
    )


def focus_summary(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Rehearsal minutes grouped by stated focus."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT focus, COUNT(*) AS calls,
               SUM(CAST((strftime('%s', rehearsal_on || ' ' || ends_at)
                   - strftime('%s', rehearsal_on || ' ' || starts_at))
                   / 60 AS INTEGER)) AS minutes,
               MIN(rehearsal_on) AS first_called,
               MAX(rehearsal_on) AS last_called
        FROM rehearsals
        WHERE production_id = ?
        GROUP BY focus
        ORDER BY minutes DESC, focus
        """,
        (production_id,),
    )


def rest_day_pattern(conn: Conn, production_id: int) -> dict[str, Any]:
    """Weekday pattern of rehearsal calls for a production.

    Company agreements usually promise a rest day; this
    counts calls per weekday so a schedule that quietly
    rehearses seven days is visible at a glance.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        "SELECT rehearsal_on FROM rehearsals WHERE production_id = ?",
        (production_id,),
    )
    names = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    counts = dict.fromkeys(names, 0)
    for row in rows:
        day = parse_date("rehearsal_on", str(row["rehearsal_on"]))
        counts[names[day.weekday()]] += 1
    quiet = [name for name, total in counts.items() if total == 0]
    return {
        "production_id": production_id,
        "rehearsals": len(rows),
        "by_weekday": counts,
        "rest_weekdays": quiet,
        "has_rest_day": bool(quiet) if rows else False,
    }
