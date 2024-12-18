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
from promptbook.store import Conn, query_dicts


def attendance_by_person(
    conn: Conn, *, since: str, until: str, limit: int = 50
) -> list[dict[str, Any]]:
    """Call attendance share per person across rehearsals in a window."""
    attendance_start, attendance_end = window(since, until)
    attendance_rows = query_dicts(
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
        (attendance_start, attendance_end, require_limit(limit)),
    )
    for attendance_row in attendance_rows:
        attendance_row["attendance_bp"] = share_bp(
            int(attendance_row["attended"]) + int(attendance_row["late"]),
            int(attendance_row["calls"]),
        )
    return attendance_rows


def contract_fees_by_person(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Signed and active contract fee exposure per person."""
    contract_fee_rows = query_dicts(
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
    return with_total_share(contract_fee_rows, "fee_share_bp", "fees_cents")


def skills_coverage(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """How many active people hold each skill, by strongest level."""
    skill_rows = query_dicts(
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
    widest_skill = max((int(skill_row["people"]) for skill_row in skill_rows), default=0)
    for skill_row in skill_rows:
        skill_row["coverage_bp"] = share_bp(int(skill_row["people"]), widest_skill)
    return skill_rows


def training_expiry_by_course(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Training currency per course: current, expiring, and lapsed."""
    training_day = as_of_date(as_of)
    training_rows = query_dicts(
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
        (training_day, training_day, training_day, training_day),
    )
    return with_share(training_rows, "lapsed_bp", "lapsed", "records")


def availability_pressure(
    conn: Conn, *, since: str, until: str, limit: int = 50
) -> list[dict[str, Any]]:
    """Unavailable days overlapping a window, per person."""
    availability_start, availability_end = window(since, until)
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
        (
            availability_end,
            availability_start,
            availability_end,
            availability_start,
            require_limit(limit),
        ),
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
    rehearsal_start, rehearsal_end = window(since, until)
    rehearsal_load_rows = query_dicts(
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
        (rehearsal_start, rehearsal_end, require_limit(limit)),
    )
    for called_person in rehearsal_load_rows:
        called_person["called_hours_x10"] = int(called_person["called_minutes"]) * 10 // 60
    return rehearsal_load_rows


def assignment_load(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Creative-team assignment load and fees per person."""
    assignment_load_rows = query_dicts(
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
    widest_assignment = max(
        (int(assigned_person["assignments"]) for assigned_person in assignment_load_rows),
        default=0,
    )
    for assigned_person in assignment_load_rows:
        assigned_person["load_bp"] = share_bp(
            int(assigned_person["assignments"]),
            widest_assignment,
        )
    return assignment_load_rows
