"""House reports: what front of house saw on the night.

One report per performance, filed by the house manager:
how many were in, how late the curtain went up, and
what went wrong. The register is the memory a run
otherwise keeps only in anecdotes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

STATUSES = ("filed", "amended")


@dataclass(frozen=True)
class HouseReport(TimestampedRecord):
    performance_id: int
    house_count: int
    curtain_delay_minutes: int
    incidents: str
    reported_by: str
    reported_on: str
    status: str
    notes: str


_REPORTS = Family("house_reports", HouseReport, "house_report")
get_house_report = _REPORTS.get
list_house_reports = _REPORTS.child_lister(
    get_performance, "performance_id", "reported_on", status_choices=STATUSES
)


def file_house_report(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    house_count: int,
    reported_on: str,
    curtain_delay_minutes: int = 0,
    incidents: str = "",
    reported_by: str = "",
    now: Stamp = None,
) -> HouseReport:
    """File the house report for one performance, once."""
    performance = get_performance(conn, performance_id)
    if house_count < 0:
        raise conflict("house_count_negative", "house count cannot be negative")
    if curtain_delay_minutes < 0:
        raise conflict("curtain_delay_negative", "curtain delay cannot be negative")
    if performance.capacity and house_count > performance.capacity:
        raise conflict("house_over_capacity", "house count exceeds capacity")
    existing = conn.execute(
        "SELECT id FROM house_reports WHERE performance_id = ?",
        (performance_id,),
    ).fetchone()
    if existing is not None:
        raise conflict("house_report_exists", "this performance already has a house report")
    return _REPORTS.create(
        conn,
        {
            "performance_id": performance_id,
            "house_count": house_count,
            "curtain_delay_minutes": curtain_delay_minutes,
            "incidents": incidents.strip(),
            "reported_by": reported_by.strip() or actor,
            "reported_on": parse_date("reported_on", reported_on).isoformat(),
            "status": "filed",
        },
        actor,
        now,
    )


def curtain_delay_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Curtain delays across a production's filed reports."""
    house_rows = query_dicts(
        conn,
        """
        SELECT h.curtain_delay_minutes, h.house_count
        FROM house_reports h
        JOIN performances p ON p.id = h.performance_id
        WHERE p.production_id = ?
        """,
        (production_id,),
    )
    delays = [int(row["curtain_delay_minutes"]) for row in house_rows]
    return {
        "production_id": production_id,
        "reports": len(house_rows),
        "late_curtains": sum(1 for delay in delays if delay > 0),
        "worst_delay_minutes": max(delays) if delays else 0,
        "average_delay_minutes": sum(delays) / len(delays) if delays else 0,
        "total_house": sum(int(row["house_count"]) for row in house_rows),
    }


def amend_house_report(
    conn: Conn,
    report_id: int,
    *,
    actor: str,
    house_count: int | None = None,
    curtain_delay_minutes: int | None = None,
    incidents: str | None = None,
    now: Stamp = None,
) -> HouseReport:
    """Correct a filed house report, marking it amended.

    Counts get revised when the box office reconciles;
    the status keeps the correction visible instead of
    quietly rewriting the night.
    """
    report = get_house_report(conn, report_id)
    changes: dict[str, Any] = {"status": "amended"}
    if house_count is not None:
        if house_count < 0:
            raise conflict("house_count_negative", "house count cannot be negative")
        performance = get_performance(conn, report.performance_id)
        if performance.capacity and house_count > performance.capacity:
            raise conflict("house_over_capacity", "house count exceeds capacity")
        changes["house_count"] = house_count
    if curtain_delay_minutes is not None:
        if curtain_delay_minutes < 0:
            raise conflict("curtain_delay_negative", "curtain delay cannot be negative")
        changes["curtain_delay_minutes"] = curtain_delay_minutes
    if incidents is not None:
        changes["incidents"] = incidents.strip()
    return _REPORTS.update(conn, report_id, changes, actor, now)


def missing_house_reports(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Past performances with no house report filed.

    The gap list is the house manager's inbox: every
    row is a night nobody wrote down while it was fresh.
    """
    cutoff = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT p.id AS performance_id, p.performance_on, p.starts_at,
               pr.code AS production_code, pr.title
        FROM performances p
        JOIN productions pr ON pr.id = p.production_id
        LEFT JOIN house_reports h ON h.performance_id = p.id
        WHERE p.performance_on < ? AND p.status != 'cancelled'
          AND h.id IS NULL
        ORDER BY p.performance_on, p.starts_at
        """,
        (cutoff,),
    )


def house_fill_by_venue(conn: Conn) -> list[dict[str, Any]]:
    """Filed house counts against capacity, grouped by venue.

    Fill by venue separates a room that is too big for
    the work from a production that is not selling.
    """
    house_rows = query_dicts(
        conn,
        """
        SELECT v.code AS venue_code, v.name AS venue_name,
               COUNT(h.id) AS reports,
               SUM(h.house_count) AS house_total,
               SUM(p.capacity) AS capacity_total
        FROM house_reports h
        JOIN performances p ON p.id = h.performance_id
        JOIN venues v ON v.id = p.venue_id
        GROUP BY v.id, v.code, v.name
        ORDER BY v.code
        """,
    )
    for row in house_rows:
        capacity = int(row["capacity_total"] or 0)
        row["fill_bp"] = int(int(row["house_total"]) * 10000 / capacity) if capacity else 0
    return house_rows
