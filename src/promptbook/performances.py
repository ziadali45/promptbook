"""Performances: one production, one venue, one curtain time.

Capacity is snapshotted from the venue when the
performance is scheduled, so later venue edits do not
rewrite history for a show already on sale.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performance_reports import performances_between, venue_load_by_month
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields
from promptbook.venues import get_venue

__all__ = ["performances_between", "venue_load_by_month"]

STATUSES = ("scheduled", "on_sale", "sold_out", "cancelled", "completed")
TRANSITIONS = {
    "scheduled": ("on_sale", "cancelled"),
    "on_sale": ("sold_out", "cancelled", "completed"),
    "sold_out": ("on_sale", "cancelled", "completed"),
    "cancelled": (),
    "completed": (),
}


@dataclass(frozen=True)
class Performance(TimestampedRecord):
    production_id: int
    venue_id: int
    performance_on: str
    starts_at: str
    doors_at: str | None
    running_minutes: int
    interval_minutes: int
    status: str
    capacity: int
    notes: str


_PERFORMANCES = Family("performances", Performance, "performance")
_SPECS: dict[str, FieldSpec] = {
    "running_minutes": ("int", (1, 1440, False)),
    "interval_minutes": ("int", (0, 240, False)),
    "capacity": ("int", (0, 100000, False)),
    "notes": ("optional_text", 500),
}

get_performance = _PERFORMANCES.get
update_performance = _PERFORMANCES.updater(_SPECS)
list_performances = _PERFORMANCES.child_lister(
    get_production,
    "production_id",
    "performance_on",
    status_choices=STATUSES,
)


def schedule_performance(
    conn: Conn,
    production_id: int,
    venue_id: int,
    *,
    actor: str,
    performance_on: str,
    starts_at: str,
    doors_at: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> Performance:
    production = get_production(conn, production_id)
    venue = get_venue(conn, venue_id)
    if not production.active or production.status == "closed":
        raise conflict("production_closed", "a closed production takes no performances")
    if not venue.active:
        raise conflict("venue_inactive", "an inactive venue hosts no performances")
    cleaned = clean_fields(values, _SPECS, partial=False)
    start = parse_time("starts_at", starts_at)
    doors = parse_time("doors_at", doors_at) if doors_at else None
    if doors is not None and doors > start:
        raise conflict("doors_after_curtain", "doors_at must not follow starts_at")
    clash = conn.execute(
        """
        SELECT id FROM performances
        WHERE venue_id = ? AND performance_on = ?
          AND starts_at = ? AND status != 'cancelled'
        """,
        (venue_id, performance_on, start),
    ).fetchone()
    if clash is not None:
        raise conflict("performance_clash", "venue already has a performance then")
    row = {
        **cleaned,
        "production_id": production_id,
        "venue_id": venue_id,
        "performance_on": parse_date("performance_on", performance_on).isoformat(),
        "starts_at": start,
        "doors_at": doors,
        "running_minutes": cleaned.get("running_minutes") or 120,
        "interval_minutes": (
            cleaned["interval_minutes"] if cleaned.get("interval_minutes") is not None else 20
        ),
        "status": "scheduled",
        "capacity": cleaned.get("capacity")
        if cleaned.get("capacity") is not None
        else venue.capacity,
    }
    return _PERFORMANCES.create(conn, row, actor, now)


set_performance_status = status_setter(
    "performances", "performance", get_performance, STATUSES, TRANSITIONS
)


def _clock_minutes(clock: str) -> int:
    hours, minutes = clock.split(":")
    return int(hours) * 60 + int(minutes)


def performance_timing(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Curtain, interval, and finish clock for one performance.

    The finish may fall after midnight for a late show; that
    is reported explicitly instead of wrapping silently, so
    front-of-house staffing never plans against a wrong day.
    """
    show = get_performance(conn, performance_id)
    curtain = _clock_minutes(show.starts_at)
    finish = curtain + show.running_minutes + show.interval_minutes
    doors_lead = None
    if show.doors_at is not None:
        doors_lead = curtain - _clock_minutes(show.doors_at)
    return {
        "performance_id": show.id,
        "performance_on": show.performance_on,
        "curtain_at": show.starts_at,
        "doors_at": show.doors_at,
        "doors_lead_minutes": doors_lead,
        "running_minutes": show.running_minutes,
        "interval_minutes": show.interval_minutes,
        "total_minutes": show.running_minutes + show.interval_minutes,
        "finishes_at": f"{(finish // 60) % 24:02d}:{finish % 60:02d}",
        "finishes_next_day": finish >= 24 * 60,
        "is_matinee": curtain < 17 * 60,
    }


def venue_day_sheet(conn: Conn, venue_id: int, *, on: str) -> list[dict[str, Any]]:
    """Every performance at one venue on one day, in order.

    Cancelled shows stay on the sheet marked as such: the
    stage door still needs to know a company was expected.
    """
    get_venue(conn, venue_id)
    day = parse_date("on", on).isoformat()
    return query_dicts(
        conn,
        """
        SELECT pf.id AS performance_id, p.code AS production_code,
               p.title, pf.starts_at, pf.doors_at,
               pf.running_minutes, pf.interval_minutes,
               pf.status, pf.capacity
        FROM performances pf
        JOIN productions p ON p.id = pf.production_id
        WHERE pf.venue_id = ? AND pf.performance_on = ?
        ORDER BY pf.starts_at, p.code
        """,
        (venue_id, day),
    )


def reschedule_performance(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    performance_on: str,
    starts_at: str,
    doors_at: str | None = None,
    now: Stamp = None,
) -> Performance:
    """Move a performance, refusing clashes and finished shows.

    Sold tickets keep their performance, so a move is only
    a date change here; notifying buyers is a box-office
    report, not a silent rewrite of their sales.
    """
    show = get_performance(conn, performance_id)
    if show.status in ("cancelled", "completed"):
        raise conflict("performance_finished", "a finished performance cannot move")
    day = parse_date("performance_on", performance_on).isoformat()
    curtain = parse_time("starts_at", starts_at)
    doors = parse_time("doors_at", doors_at) if doors_at else show.doors_at
    if doors is not None and doors > curtain:
        raise conflict("doors_after_curtain", "doors_at must not follow starts_at")
    clash = conn.execute(
        """
        SELECT id FROM performances
        WHERE venue_id = ? AND performance_on = ? AND starts_at = ?
          AND status != 'cancelled' AND id != ?
        """,
        (show.venue_id, day, curtain, performance_id),
    ).fetchone()
    if clash is not None:
        raise conflict("performance_clash", "venue already has a performance then")
    return _PERFORMANCES.update(
        conn,
        performance_id,
        {"performance_on": day, "starts_at": curtain, "doors_at": doors},
        actor,
        now,
    )


def clone_performance(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    performance_on: str,
    now: Stamp = None,
) -> Performance:
    """Add another performance of the same show on a new date.

    Curtain, doors, running time, interval, and capacity
    carry over; status starts scheduled and ticket types
    are not copied, because pricing for an added date is
    a fresh box-office decision.
    """
    source = get_performance(conn, performance_id)
    return schedule_performance(
        conn,
        source.production_id,
        source.venue_id,
        actor=actor,
        now=now,
        performance_on=performance_on,
        starts_at=source.starts_at,
        doors_at=source.doors_at,
        running_minutes=source.running_minutes,
        interval_minutes=source.interval_minutes,
        capacity=source.capacity,
        notes=source.notes,
    )


def change_capacity(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    capacity: int,
    now: Stamp = None,
) -> Performance:
    """Resize a house, never below seats already sold.

    Capacity is a snapshot taken at scheduling; this is
    the deliberate correction path when a venue re-seats,
    and it refuses to strand confirmed buyers.
    """
    show = get_performance(conn, performance_id)
    if capacity < 0:
        raise conflict("capacity_negative", "capacity must not be negative")
    row = conn.execute(
        """
        SELECT COALESCE(SUM(quantity), 0) FROM ticket_sales
        WHERE performance_id = ? AND status = 'confirmed'
        """,
        (performance_id,),
    ).fetchone()
    if capacity < int(row[0]):
        raise conflict("capacity_below_sold", "capacity is below seats already sold")
    if show.status in ("cancelled", "completed"):
        raise conflict("performance_finished", "a finished performance cannot resize")
    return _PERFORMANCES.update(conn, performance_id, {"capacity": capacity}, actor, now)


def venue_turnarounds(conn: Conn, venue_id: int, *, on: str) -> list[dict[str, Any]]:
    """Gaps between same-day performances at one venue.

    The gap runs from the previous finish (curtain plus
    running and interval) to the next doors time, which
    is the window front of house actually has to reset.
    """
    sheet = [row for row in venue_day_sheet(conn, venue_id, on=on) if row["status"] != "cancelled"]
    turnarounds = []
    for earlier, later in pairwise(sheet):
        finish = (
            _clock_minutes(str(earlier["starts_at"]))
            + int(earlier["running_minutes"])
            + int(earlier["interval_minutes"])
        )
        doors = _clock_minutes(str(later["doors_at"] or later["starts_at"]))
        turnarounds.append(
            {
                "after_performance_id": earlier["performance_id"],
                "before_performance_id": later["performance_id"],
                "gap_minutes": doors - finish,
                "tight": doors - finish < 45,
            }
        )
    return turnarounds


def double_performance_days(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Days with more than one performance of a production.

    Matinee-plus-evening days drive cast fatigue and
    front-of-house rotas, so they are listed with the
    curtain times rather than buried in the calendar.
    """
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT performance_on, COUNT(*) AS performances,
               GROUP_CONCAT(starts_at, ', ') AS curtain_times,
               SUM(capacity) AS seats_offered
        FROM performances
        WHERE production_id = ? AND status != 'cancelled'
        GROUP BY performance_on
        HAVING COUNT(*) > 1
        ORDER BY performance_on
        """,
        (production_id,),
    )


def dark_days(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Stretches with no performance inside a production run."""
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT DISTINCT performance_on FROM performances
        WHERE production_id = ? AND status != 'cancelled'
        ORDER BY performance_on
        """,
        (production_id,),
    )
    played = [parse_date("performance_on", str(row["performance_on"])) for row in rows]
    stretches = []
    for earlier, later in pairwise(played):
        idle = (later - earlier).days - 1
        if idle > 0:
            stretches.append(
                {"after": earlier.isoformat(), "before": later.isoformat(), "dark_days": idle}
            )
    return stretches


def run_bookends(conn: Conn, production_id: int) -> dict[str, Any]:
    """First and last played performances of a production."""
    show_record = get_production(conn, production_id)
    played_rows = query_dicts(
        conn,
        """
        SELECT id AS performance_id, performance_on, starts_at, status
        FROM performances
        WHERE production_id = ? AND status != 'cancelled'
        ORDER BY performance_on, starts_at
        """,
        (production_id,),
    )
    return {
        "production_id": show_record.id,
        "code": show_record.code,
        "performances": len(played_rows),
        "first": played_rows[0] if played_rows else None,
        "last": played_rows[-1] if played_rows else None,
    }
