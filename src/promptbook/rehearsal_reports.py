"""Rehearsal reports: follow-ups and focus.

Split from ``rehearsals`` so scheduling rules and the
reports company management reads stay separately
readable.
"""

from __future__ import annotations

from itertools import pairwise
from typing import Any

from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import WEEKDAYS, parse_date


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
    counts = dict.fromkeys(WEEKDAYS, 0)
    for row in rows:
        day = parse_date("rehearsal_on", str(row["rehearsal_on"]))
        counts[WEEKDAYS[day.weekday()]] += 1
    quiet = [name for name, total in counts.items() if total == 0]
    return {
        "production_id": production_id,
        "rehearsals": len(rows),
        "by_weekday": counts,
        "rest_weekdays": quiet,
        "has_rest_day": bool(quiet) if rows else False,
    }


def called_hours(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Rehearsal minutes each person was called for.

    Called time, not attended time: contracts and rest
    rules run on calls, so excused and absent calls
    still count toward the hours a person was held.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT p.id AS person_id, p.name AS person_name,
               r.starts_at, r.ends_at
        FROM rehearsal_calls c
        JOIN rehearsals r ON r.id = c.rehearsal_id
        JOIN people p ON p.id = c.person_id
        WHERE r.production_id = ?
        ORDER BY p.name
        """,
        (production_id,),
    )
    totals: dict[int, dict[str, Any]] = {}
    for row in rows:
        entry = totals.setdefault(
            int(row["person_id"]),
            {
                "person_id": int(row["person_id"]),
                "person_name": row["person_name"],
                "calls": 0,
                "minutes": 0,
            },
        )
        start_h, start_m = (int(part) for part in str(row["starts_at"]).split(":"))
        end_h, end_m = (int(part) for part in str(row["ends_at"]).split(":"))
        entry["calls"] += 1
        entry["minutes"] += (end_h * 60 + end_m) - (start_h * 60 + start_m)
    return sorted(totals.values(), key=lambda item: (-item["minutes"], item["person_name"]))


def rehearsal_cadence(conn: Conn, production_id: int) -> dict[str, Any]:
    """Spacing between rehearsals as opening approaches.

    Directors tighten cadence near tech week; the gap
    trend shows whether the schedule is actually doing
    that or merely hoping to.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT rehearsal_on FROM rehearsals
        WHERE production_id = ?
        ORDER BY rehearsal_on, starts_at
        """,
        (production_id,),
    )
    days = [parse_date("rehearsal_on", str(row["rehearsal_on"])) for row in rows]
    gaps = [(later - earlier).days for earlier, later in pairwise(days)]
    first_half = gaps[: len(gaps) // 2]
    second_half = gaps[len(gaps) // 2 :]
    return {
        "production_id": production_id,
        "rehearsals": len(days),
        "gaps_days": gaps,
        "average_gap_days": sum(gaps) / len(gaps) if gaps else None,
        "tightening": bool(
            first_half
            and second_half
            and sum(second_half) / len(second_half) < sum(first_half) / len(first_half)
        ),
    }


def call_time_pattern(conn: Conn, production_id: int) -> dict[str, Any]:
    """Earliest, latest, and modal rehearsal start times.

    A company called at shifting hours cannot plan
    childcare or second jobs; the pattern shows whether
    the schedule respects a routine.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT starts_at FROM rehearsals WHERE production_id = ?
        ORDER BY starts_at
        """,
        (production_id,),
    )
    starts = [str(row["starts_at"]) for row in rows]
    tally: dict[str, int] = {}
    for start in starts:
        tally[start] = tally.get(start, 0) + 1
    modal = max(tally.items(), key=lambda item: (item[1], item[0])) if tally else (None, 0)
    return {
        "production_id": production_id,
        "rehearsals": len(starts),
        "earliest_start": starts[0] if starts else None,
        "latest_start": starts[-1] if starts else None,
        "modal_start": modal[0],
        "modal_calls": modal[1],
        "distinct_starts": len(tally),
    }
