"""People analytics: attendance, workload, contracts, training."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import (
    as_of_date,
    require_limit,
    share_bp,
    window,
    with_share,
    with_total_share,
)
from promptbook.errors import validation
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


def contract_fees_by_person(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Signed and active contract fee exposure per person."""
    rows = query_dicts(
        conn,
        """
        SELECT pe.id AS person_id, pe.name, COUNT(c.id) AS contracts,
               COALESCE(SUM(c.fee_cents), 0) AS fees_cents,
               MIN(c.starts_on) AS earliest_start, MAX(c.ends_on) AS latest_end
        FROM people pe JOIN contracts c ON c.person_id = pe.id
        WHERE c.status IN ('signed', 'active')
        GROUP BY pe.id, pe.name
        ORDER BY fees_cents DESC, pe.name LIMIT ?
        """,
        (require_limit(limit),),
    )
    return with_total_share(rows, "fee_share_bp", "fees_cents")


def skills_coverage(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """How many active people hold each skill, by strongest level."""
    rows = query_dicts(
        conn,
        """
        SELECT s.skill, COUNT(DISTINCT s.person_id) AS people,
               SUM(s.level = 'expert') AS experts,
               SUM(s.level = 'competent') AS competent,
               SUM(s.level = 'learning') AS learning
        FROM person_skills s JOIN people pe ON pe.id = s.person_id
        WHERE pe.active = 1
        GROUP BY s.skill ORDER BY people DESC, s.skill LIMIT ?
        """,
        (require_limit(limit),),
    )
    widest = max((int(row["people"]) for row in rows), default=0)
    for row in rows:
        row["coverage_bp"] = share_bp(int(row["people"]), widest)
    return rows


def training_expiry_by_course(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Training currency per course: current, expiring, and lapsed."""
    day = as_of_date(as_of)
    rows = query_dicts(
        conn,
        """
        SELECT course, COUNT(*) AS records,
               SUM(expires_on IS NULL OR expires_on > date(?, '+60 days'))
                   AS current_records,
               SUM(expires_on BETWEEN ? AND date(?, '+60 days')) AS expiring_soon,
               SUM(expires_on < ?) AS lapsed
        FROM training_records
        GROUP BY course ORDER BY lapsed DESC, course
        """,
        (day, day, day, day),
    )
    return with_share(rows, "lapsed_bp", "lapsed", "records")


def availability_pressure(
    conn: Conn, *, since: str, until: str, limit: int = 50
) -> list[dict[str, Any]]:
    """Unavailable days overlapping a window, per person."""
    start, end = window(since, until)
    pressure = query_dicts(
        conn,
        """
        SELECT pe.id AS person_id, pe.name, COUNT(a.id) AS windows,
               SUM(CAST(julianday(MIN(a.ends_on, ?))
                        - julianday(MAX(a.starts_on, ?)) + 1 AS INTEGER))
                   AS unavailable_days
        FROM availability a JOIN people pe ON pe.id = a.person_id
        WHERE a.kind = 'unavailable'
          AND a.starts_on <= ? AND a.ends_on >= ?
        GROUP BY pe.id, pe.name
        ORDER BY unavailable_days DESC, pe.name LIMIT ?
        """,
        (end, start, end, start, require_limit(limit)),
    )
    span = max((int(person["unavailable_days"] or 0) for person in pressure), default=0)
    for person in pressure:
        person["pressure_bp"] = share_bp(int(person["unavailable_days"] or 0), span)
    return pressure


def emergency_contact_coverage(conn: Conn) -> list[dict[str, Any]]:
    """Emergency-contact coverage per person kind."""
    coverage = query_dicts(
        conn,
        """
        SELECT pe.kind, COUNT(DISTINCT pe.id) AS people,
               COUNT(DISTINCT c.person_id) AS covered,
               COUNT(c.id) AS contacts,
               COALESCE(SUM(c.is_primary), 0) AS primary_contacts
        FROM people pe
        LEFT JOIN emergency_contacts c ON c.person_id = pe.id
        WHERE pe.active = 1
        GROUP BY pe.kind ORDER BY people DESC, pe.kind
        """,
    )
    for group in coverage:
        group["coverage_bp"] = share_bp(int(group["covered"]), int(group["people"]))
        group["uncovered"] = int(group["people"]) - int(group["covered"])
    return coverage


def rehearsal_load(conn: Conn, *, since: str, until: str, limit: int = 50) -> list[dict[str, Any]]:
    """Called rehearsal hours per person in a window."""
    start, end = window(since, until)
    load = query_dicts(
        conn,
        """
        SELECT pe.id AS person_id, pe.name, COUNT(c.id) AS calls,
               COALESCE(SUM(
                   (CAST(substr(r.ends_at, 1, 2) AS INTEGER) * 60
                    + CAST(substr(r.ends_at, 4, 2) AS INTEGER))
                   - (CAST(substr(r.starts_at, 1, 2) AS INTEGER) * 60
                      + CAST(substr(r.starts_at, 4, 2) AS INTEGER))
               ), 0) AS called_minutes,
               COUNT(DISTINCT r.production_id) AS productions
        FROM rehearsal_calls c
        JOIN rehearsals r ON r.id = c.rehearsal_id
        JOIN people pe ON pe.id = c.person_id
        WHERE r.rehearsal_on BETWEEN ? AND ?
          AND c.status IN ('called', 'confirmed', 'attended', 'late')
        GROUP BY pe.id, pe.name
        ORDER BY called_minutes DESC, pe.name LIMIT ?
        """,
        (start, end, require_limit(limit)),
    )
    for person in load:
        person["called_hours_x10"] = int(person["called_minutes"]) * 10 // 60
    return load


def assignment_load(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Creative-team assignment load and fees per person."""
    load = query_dicts(
        conn,
        """
        SELECT pe.id AS person_id, pe.name,
               COUNT(a.id) AS assignments,
               COUNT(DISTINCT a.production_id) AS productions,
               COALESCE(SUM(a.fee_cents), 0) AS fees_cents,
               COALESCE(SUM(a.status = 'confirmed'), 0) AS confirmed
        FROM people pe
        JOIN production_assignments a ON a.person_id = pe.id
        WHERE a.status IN ('engaged', 'confirmed')
        GROUP BY pe.id, pe.name
        ORDER BY assignments DESC, pe.name LIMIT ?
        """,
        (require_limit(limit),),
    )
    widest = max((int(person["assignments"]) for person in load), default=0)
    for person in load:
        person["load_bp"] = share_bp(int(person["assignments"]), widest)
    return load


def contract_expiry_horizon(
    conn: Conn, *, as_of: str, horizon_days: int = 60
) -> list[dict[str, Any]]:
    """Contracts ending inside a horizon, fees exposed per kind."""
    day = as_of_date(as_of)
    if isinstance(horizon_days, bool) or not 1 <= horizon_days <= 730:
        raise validation("horizon_invalid", "horizon_days must be 1..730")
    horizon = query_dicts(
        conn,
        """
        SELECT kind, COUNT(*) AS contracts,
               COUNT(DISTINCT person_id) AS people,
               COALESCE(SUM(fee_cents), 0) AS fees_cents,
               MIN(ends_on) AS first_end, MAX(ends_on) AS last_end
        FROM contracts
        WHERE status IN ('signed', 'active')
          AND ends_on BETWEEN ? AND date(?, '+' || ? || ' days')
        GROUP BY kind ORDER BY fees_cents DESC, kind
        """,
        (day, day, horizon_days),
    )
    total = sum(int(row["fees_cents"]) for row in horizon)
    for row in horizon:
        row["fee_share_bp"] = share_bp(int(row["fees_cents"]), total)
    return horizon


def cover_depth_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Understudy cover: roles with a cover against roles without."""
    depth = query_dicts(
        conn,
        """
        SELECT p.title,
               COUNT(DISTINCT r.id) AS roles,
               COUNT(DISTINCT CASE WHEN c.is_cover = 1
                                   AND c.status = 'accepted'
                              THEN r.id END) AS covered_roles,
               COALESCE(SUM(CASE WHEN c.is_cover = 1
                                 AND c.status = 'accepted'
                            THEN 1 ELSE 0 END), 0) AS covers
        FROM productions p
        JOIN roles r ON r.production_id = p.id AND r.active = 1
        LEFT JOIN castings c ON c.role_id = r.id
        WHERE p.active = 1
        GROUP BY p.id, p.title ORDER BY p.title
        """,
    )
    return with_share(depth, "cover_bp", "covered_roles", "roles")


def late_arrival_rate(
    conn: Conn, *, since: str, until: str, limit: int = 50
) -> list[dict[str, Any]]:
    """People most often late to rehearsal calls in a window."""
    latecomers = query_dicts(
        conn,
        """
        SELECT p.name, COUNT(*) AS calls,
               SUM(c.status = 'late') AS late,
               SUM(c.status = 'absent') AS absent,
               SUM(c.status IN ('attended', 'late')) AS present
        FROM rehearsal_calls c
        JOIN rehearsals r ON r.id = c.rehearsal_id
        JOIN people p ON p.id = c.person_id
        WHERE r.rehearsal_on BETWEEN ? AND ?
          AND c.status IN ('attended', 'late', 'absent', 'excused')
        GROUP BY p.id, p.name
        HAVING late > 0
        ORDER BY late DESC, p.name LIMIT ?
        """,
        (*window(since, until), require_limit(limit)),
    )
    return with_share(latecomers, "late_bp", "late", "calls")


def skill_level_mix(conn: Conn) -> list[dict[str, Any]]:
    """Recorded skills by proficiency level, people behind them."""
    levels = query_dicts(
        conn,
        """
        SELECT level, COUNT(*) AS records,
               COUNT(DISTINCT person_id) AS people,
               COUNT(DISTINCT skill) AS distinct_skills
        FROM person_skills
        GROUP BY level ORDER BY records DESC, level
        """,
    )
    return with_total_share(levels, "record_share_bp", "records")
