"""Rehearsals: calls against a production, with time guards."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date, parse_time, parse_window
from promptbook.validation import FieldSpec, clean_fields, require_present


@dataclass(frozen=True)
class Rehearsal(TimestampedRecord):
    production_id: int
    rehearsal_on: str
    starts_at: str
    ends_at: str
    venue: str
    called_by: str
    focus: str
    notes: str


_REHEARSALS = Family("rehearsals", Rehearsal, "rehearsal")
_SPECS: dict[str, FieldSpec] = {
    "venue": ("optional_text", 160),
    "called_by": ("text", 100),
    "focus": ("optional_text", 200),
    "notes": ("optional_text", 500),
}

# fmt: off
get_rehearsal = _REHEARSALS.get
update_rehearsal = _REHEARSALS.updater(_SPECS)
list_rehearsals = _REHEARSALS.child_lister(
    get_production, "production_id", "rehearsal_on")


def schedule_rehearsal(conn: Conn, production_id: int, *,
                       actor: str, rehearsal_on: str,
                       starts_at: str, ends_at: str,
                       now: Stamp = None,
                       **values: Any) -> Rehearsal:
    production = get_production(conn, production_id)
    if not production.active or production.status == "closed":
        raise conflict("production_closed",
                       "a closed production takes no rehearsals")
    cleaned = clean_fields(values, _SPECS, partial=False)
    require_present(cleaned, "rehearsal", "called_by")
    day = parse_date("rehearsal_on", rehearsal_on).isoformat()
    start = parse_time("starts_at", starts_at)
    end = parse_time("ends_at", ends_at)
    if end <= start:
        raise conflict("rehearsal_times_inverted",
                       "ends_at must follow starts_at")
    row = {**cleaned, "production_id": production_id,
           "rehearsal_on": day, "starts_at": start,
           "ends_at": end}
    return _REHEARSALS.create(conn, row, actor, now)


def rehearsals_between(conn: Conn, *, since: str,
                       until: str) -> list[dict[str, Any]]:
    parse_window(since, until)
    return query_dicts(conn, """
        SELECT r.id AS rehearsal_id, p.code AS production_code,
               r.rehearsal_on, r.starts_at, r.ends_at, r.venue,
               r.focus
        FROM rehearsals r
        JOIN productions p ON p.id = r.production_id
        WHERE r.rehearsal_on BETWEEN ? AND ?
        ORDER BY r.rehearsal_on, r.starts_at, p.code""",
        (since, until))
# fmt: on


def rehearsal_load(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Rehearsal minutes per ISO week for one production.

    Weeks are Monday-anchored through SQLite's weekday
    modifier so a Sunday call belongs to the week that is
    ending, matching how company schedules are printed.
    """
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT date(rehearsal_on, 'weekday 0', '-6 days')
                   AS week_starting,
               COUNT(*) AS rehearsals,
               SUM(CAST((strftime('%s', rehearsal_on || ' ' || ends_at)
                   - strftime('%s', rehearsal_on || ' ' || starts_at))
                   / 60 AS INTEGER)) AS minutes,
               COUNT(DISTINCT rehearsal_on) AS days_called
        FROM rehearsals
        WHERE production_id = ?
        GROUP BY week_starting
        ORDER BY week_starting
        """,
        (production_id,),
    )


def rehearsal_minutes(conn: Conn, rehearsal_id: int) -> int:
    """Length of one rehearsal call in whole minutes."""
    call = get_rehearsal(conn, rehearsal_id)
    start_h, start_m = call.starts_at.split(":")
    end_h, end_m = call.ends_at.split(":")
    return (int(end_h) * 60 + int(end_m)) - (int(start_h) * 60 + int(start_m))


def room_clashes(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Rehearsals double-booked into the same named room.

    Room names are free text on rehearsals, so matching is
    case-insensitive and blank rooms never clash: an
    unassigned call cannot collide with another unassigned.
    """
    parse_window(since, until)
    return query_dicts(
        conn,
        """
        SELECT a.id AS first_id, b.id AS second_id,
               a.venue, a.rehearsal_on,
               a.starts_at AS first_starts, a.ends_at AS first_ends,
               b.starts_at AS second_starts, b.ends_at AS second_ends
        FROM rehearsals a
        JOIN rehearsals b ON b.id > a.id
          AND lower(b.venue) = lower(a.venue)
          AND b.rehearsal_on = a.rehearsal_on
          AND b.starts_at < a.ends_at AND b.ends_at > a.starts_at
        WHERE a.venue != '' AND a.rehearsal_on BETWEEN ? AND ?
        ORDER BY a.rehearsal_on, a.venue, a.starts_at
        """,
        (since, until),
    )


def daily_rehearsal_load(
    conn: Conn, production_id: int, *, since: str, until: str
) -> list[dict[str, Any]]:
    """Calls and minutes per rehearsal day in a window.

    Rest-rule checks read this shape: a day with minutes
    but no gap either side is visible without re-aggregating
    the underlying calls in the caller.
    """
    get_production(conn, production_id)
    parse_window(since, until)
    return query_dicts(
        conn,
        """
        SELECT rehearsal_on, COUNT(*) AS calls,
               SUM(CAST((strftime('%s', rehearsal_on || ' ' || ends_at)
                   - strftime('%s', rehearsal_on || ' ' || starts_at))
                   / 60 AS INTEGER)) AS minutes,
               MIN(starts_at) AS first_call, MAX(ends_at) AS last_finish
        FROM rehearsals
        WHERE production_id = ? AND rehearsal_on BETWEEN ? AND ?
        GROUP BY rehearsal_on
        ORDER BY rehearsal_on
        """,
        (production_id, since, until),
    )


def longest_rehearsal_streak(conn: Conn, production_id: int) -> dict[str, Any]:
    """Longest run of consecutive rehearsal days.

    Rest-day rules are checked against this: a streak
    longer than the company agreement allows is visible
    here before calls are confirmed with the cast.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT DISTINCT rehearsal_on FROM rehearsals
        WHERE production_id = ? ORDER BY rehearsal_on
        """,
        (production_id,),
    )
    best = current = 0
    best_end = previous = None
    for row in rows:
        day = parse_date("rehearsal_on", str(row["rehearsal_on"]))
        current = current + 1 if previous and (day - previous).days == 1 else 1
        if current > best:
            best, best_end = current, day.isoformat()
        previous = day
    return {
        "production_id": production_id,
        "longest_streak_days": best,
        "streak_ends_on": best_end,
        "rehearsal_days": len(rows),
    }


def rehearsal_gaps(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Dark stretches between rehearsal days, longest first.

    A gap is whole days with no call between two called
    days; the company manager uses it to spot momentum
    lost to venue or cast unavailability.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT DISTINCT rehearsal_on FROM rehearsals
        WHERE production_id = ? ORDER BY rehearsal_on
        """,
        (production_id,),
    )
    days = [parse_date("rehearsal_on", str(row["rehearsal_on"])) for row in rows]
    gaps = [
        {
            "after": earlier.isoformat(),
            "before": later.isoformat(),
            "dark_days": (later - earlier).days - 1,
        }
        for earlier, later in pairwise(days)
        if (later - earlier).days > 1
    ]
    return sorted(gaps, key=lambda gap: -int(gap["dark_days"]))


def duplicate_rehearsal(
    conn: Conn,
    rehearsal_id: int,
    *,
    actor: str,
    rehearsal_on: str,
    now: Stamp = None,
) -> Rehearsal:
    """Repeat a rehearsal call on another day.

    Times, room, caller, and focus carry over; the cast
    calls do not, because availability differs by day
    and must be re-confirmed for the new date.
    """
    source = get_rehearsal(conn, rehearsal_id)
    return schedule_rehearsal(
        conn,
        source.production_id,
        actor=actor,
        now=now,
        rehearsal_on=rehearsal_on,
        starts_at=source.starts_at,
        ends_at=source.ends_at,
        venue=source.venue,
        called_by=source.called_by,
        focus=source.focus,
        notes=source.notes,
    )


def person_weekly_load(
    conn: Conn, person_id: int, *, since: str, until: str
) -> list[dict[str, Any]]:
    """One person's called rehearsal minutes per week.

    Excused and absent calls do not count toward load;
    the person was not in the room, however the call
    sheet originally read.
    """
    parse_window(since, until)
    return query_dicts(
        conn,
        """
        SELECT date(r.rehearsal_on, 'weekday 0', '-6 days')
                   AS week_starting,
               COUNT(*) AS calls,
               SUM(CAST((strftime('%s', r.rehearsal_on || ' ' || r.ends_at)
                   - strftime('%s', r.rehearsal_on || ' ' || r.starts_at))
                   / 60 AS INTEGER)) AS minutes
        FROM rehearsal_calls c
        JOIN rehearsals r ON r.id = c.rehearsal_id
        WHERE c.person_id = ? AND r.rehearsal_on BETWEEN ? AND ?
          AND c.status NOT IN ('absent', 'excused')
        GROUP BY week_starting
        ORDER BY week_starting
        """,
        (person_id, since, until),
    )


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


def room_utilisation(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Rehearsal minutes booked per room in a window.

    Rooms are free-text venue names on the rehearsal, so
    blank venues are reported as unassigned rather than
    dropped; a room nobody names is still a booking gap.
    """
    start = parse_date("since", since).isoformat()
    end = parse_date("until", until).isoformat()
    if end < start:
        raise conflict("window_inverted", "until must not precede since")
    return query_dicts(
        conn,
        """
        SELECT CASE WHEN venue = '' THEN '(unassigned)' ELSE venue END AS room,
               COUNT(*) AS rehearsals,
               CAST(SUM((julianday(rehearsal_on || ' ' || ends_at)
                         - julianday(rehearsal_on || ' ' || starts_at)) * 1440)
                    AS INTEGER) AS minutes,
               COUNT(DISTINCT production_id) AS productions
        FROM rehearsals
        WHERE rehearsal_on BETWEEN ? AND ?
        GROUP BY room
        ORDER BY minutes DESC, room
        """,
        (start, end),
    )


def person_call_conflicts(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """People called to overlapping rehearsals on one day.

    Two productions rehearsing at once is normal; the
    same person called to both is not. Excused absences
    are excluded because that call is already resolved.
    """
    start = parse_date("since", since).isoformat()
    end = parse_date("until", until).isoformat()
    if end < start:
        raise conflict("window_inverted", "until must not precede since")
    return query_dicts(
        conn,
        """
        SELECT p.id AS person_id, p.name AS person_name,
               a.rehearsal_on,
               a.id AS first_rehearsal_id, b.id AS second_rehearsal_id,
               a.starts_at AS first_starts, a.ends_at AS first_ends,
               b.starts_at AS second_starts, b.ends_at AS second_ends
        FROM rehearsal_calls ca
        JOIN rehearsals a ON a.id = ca.rehearsal_id
        JOIN rehearsal_calls cb
          ON cb.person_id = ca.person_id AND cb.id > ca.id
        JOIN rehearsals b ON b.id = cb.rehearsal_id
        JOIN people p ON p.id = ca.person_id
        WHERE a.rehearsal_on = b.rehearsal_on
          AND a.rehearsal_on BETWEEN ? AND ?
          AND a.starts_at < b.ends_at AND b.starts_at < a.ends_at
          AND ca.status NOT IN ('absent', 'excused')
          AND cb.status NOT IN ('absent', 'excused')
        ORDER BY a.rehearsal_on, p.name
        """,
        (start, end),
    )


def attendance_rate(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Call attendance per person for one production.

    Excused calls leave the denominator; late counts as
    attended but is shown separately, because a company
    that is always late has a different problem from one
    that does not show.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT p.id AS person_id, p.name AS person_name,
               COUNT(*) AS calls,
               SUM(c.status IN ('attended', 'late')) AS attended,
               SUM(c.status = 'late') AS late,
               SUM(c.status = 'absent') AS absent,
               SUM(c.status = 'excused') AS excused
        FROM rehearsal_calls c
        JOIN rehearsals r ON r.id = c.rehearsal_id
        JOIN people p ON p.id = c.person_id
        WHERE r.production_id = ?
        GROUP BY p.id
        ORDER BY p.name
        """,
        (production_id,),
    )
    for row in rows:
        counted = int(row["calls"]) - int(row["excused"])
        row["attendance_bp"] = int(row["attended"]) * 10000 // counted if counted else 0
    return rows
