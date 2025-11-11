"""Performance reports: calendars and venue load.

Split from ``performances`` so scheduling rules stay in
one place and read-only calendar queries in another.
"""

from __future__ import annotations

from itertools import pairwise
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import WEEKDAYS, parse_date, parse_window
from promptbook.venues import get_venue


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


def occupancy_by_performance(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Seats sold against capacity for every performance.

    Cancelled performances stay listed with their sales
    so refunds owed are visible next to the house that
    never happened.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT pf.id AS performance_id, pf.performance_on,
               pf.starts_at, pf.status, pf.capacity,
               COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.quantity END), 0) AS sold,
               COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.total_cents END), 0) AS gross_cents
        FROM performances pf
        LEFT JOIN ticket_sales s ON s.performance_id = pf.id
        WHERE pf.production_id = ?
        GROUP BY pf.id
        ORDER BY pf.performance_on, pf.starts_at
        """,
        (production_id,),
    )
    for row in rows:
        capacity = int(row["capacity"])
        row["occupancy_bp"] = share_bp(int(row["sold"]), capacity)
    return rows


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


def sellout_performances(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Performances at or near capacity, fullest first.

    Near means nine tenths full: those are the nights a
    waitlist or an added performance would have paid.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT pf.id AS performance_id, pf.performance_on,
               pf.starts_at, pf.capacity,
               COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.quantity END), 0) AS sold
        FROM performances pf
        LEFT JOIN ticket_sales s ON s.performance_id = pf.id
        WHERE pf.production_id = ? AND pf.status != 'cancelled'
          AND pf.capacity > 0
        GROUP BY pf.id
        ORDER BY sold * 1.0 / pf.capacity DESC, pf.performance_on
        """,
        (production_id,),
    )
    full = []
    for row in rows:
        occupancy_bp = share_bp(int(row["sold"]), int(row["capacity"]))
        if occupancy_bp >= 9000:
            row["occupancy_bp"] = occupancy_bp
            row["sold_out"] = occupancy_bp >= 10000
            full.append(row)
    return full


def curtain_pattern(conn: Conn, production_id: int) -> dict[str, Any]:
    """Matinee and evening split of a production run.

    Scheduling reads this against sales: a run heavy
    with matinees that sell like evenings is leaving
    the evening premium uncollected.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT starts_at, performance_on
        FROM performances
        WHERE production_id = ? AND status != 'cancelled'
        ORDER BY performance_on, starts_at
        """,
        (production_id,),
    )
    matinees = sum(1 for row in rows if str(row["starts_at"]) < "17:00")
    evenings = len(rows) - matinees
    return {
        "production_id": production_id,
        "performances": len(rows),
        "matinees": matinees,
        "evenings": evenings,
        "matinee_share_bp": share_bp(matinees, len(rows)),
        "first_curtain": rows[0]["starts_at"] if rows else None,
    }


def weekday_sales(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Confirmed tickets by performance weekday.

    Friday and Saturday usually carry a run; a weekday
    that sells like a weekend is where an added
    performance or a price change belongs.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT pf.performance_on, pf.capacity,
               COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.quantity END), 0) AS sold,
               COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.total_cents END), 0) AS gross_cents
        FROM performances pf
        LEFT JOIN ticket_sales s ON s.performance_id = pf.id
        WHERE pf.production_id = ? AND pf.status != 'cancelled'
        GROUP BY pf.id
        """,
        (production_id,),
    )
    totals = {
        name: {"performances": 0, "sold": 0, "capacity": 0, "gross_cents": 0} for name in WEEKDAYS
    }
    for row in rows:
        weekday = WEEKDAYS[parse_date("performance_on", str(row["performance_on"])).weekday()]
        entry = totals[weekday]
        entry["performances"] += 1
        entry["sold"] += int(row["sold"])
        entry["capacity"] += int(row["capacity"])
        entry["gross_cents"] += int(row["gross_cents"])
    return [{"weekday": name, **totals[name]} for name in WEEKDAYS if totals[name]["performances"]]


def matinee_evening_split(conn: Conn, production_id: int) -> dict[str, Any]:
    """Matinee versus evening balance for one production.

    Matinees carry different audiences and staffing;
    a run that drifts all-evening loses schools and
    older patrons the matinee exists for.
    """
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT starts_at, capacity FROM performances
        WHERE production_id = ? AND status != 'cancelled'
        """,
        (production_id,),
    )
    buckets = {"matinee": [0, 0], "evening": [0, 0]}
    for row in rows:
        slot = "matinee" if str(row["starts_at"]) < "17:00" else "evening"
        buckets[slot][0] += 1
        buckets[slot][1] += int(row["capacity"])
    total = sum(count for count, _seats in buckets.values())
    return {
        "production_id": production_id,
        "performances": total,
        "matinees": buckets["matinee"][0],
        "evenings": buckets["evening"][0],
        "matinee_seats": buckets["matinee"][1],
        "evening_seats": buckets["evening"][1],
        "matinee_share_bp": share_bp(buckets["matinee"][0], total),
    }
