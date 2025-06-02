"""Performances: one production, one venue, one curtain time.

Capacity is snapshotted from the venue when the
performance is scheduled, so later venue edits do not
rewrite history for a show already on sale.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date, parse_time, parse_window
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields
from promptbook.venues import get_venue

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
