"""Rehearsal calls: who is called, and whether they came.

A call binds one person to one rehearsal, optionally in a
role. The same person cannot be called twice to one
rehearsal, nor to two rehearsals whose times overlap on
the same day, because a company cannot rehearse a person
in two rooms at once.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.rehearsals import get_rehearsal
from promptbook.roles import get_role
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields

STATUSES = ("called", "confirmed", "attended", "late", "absent", "excused")
TRANSITIONS = {
    "called": ("confirmed", "attended", "late", "absent", "excused"),
    "confirmed": ("attended", "late", "absent", "excused"),
    "attended": (),
    "late": (),
    "absent": ("excused",),
    "excused": (),
}


@dataclass(frozen=True)
class RehearsalCall(TimestampedRecord):
    rehearsal_id: int
    person_id: int
    role_id: int | None
    call_time: str | None
    status: str
    arrived_at: str | None
    absence_reason: str
    notes: str


_CALLS = Family("rehearsal_calls", RehearsalCall, "rehearsal_call")
_SPECS: dict[str, FieldSpec] = {
    "absence_reason": ("optional_text", 300),
    "notes": ("optional_text", 500),
}

get_call = _CALLS.get
list_calls = _CALLS.child_lister(
    get_rehearsal, "rehearsal_id", "call_time", status_choices=STATUSES
)


def _check_not_double_booked(conn: Conn, rehearsal_id: int, person_id: int) -> None:
    rehearsal = get_rehearsal(conn, rehearsal_id)
    clash = conn.execute(
        """
        SELECT c.id FROM rehearsal_calls c
        JOIN rehearsals r ON r.id = c.rehearsal_id
        WHERE c.person_id = ? AND r.rehearsal_on = ?
          AND r.starts_at < ? AND r.ends_at > ?
          AND c.status NOT IN ('absent', 'excused')
        """,
        (person_id, rehearsal.rehearsal_on, rehearsal.ends_at, rehearsal.starts_at),
    ).fetchone()
    if clash is not None:
        raise conflict(
            "person_double_booked",
            "person is already called to an overlapping rehearsal",
        )


def create_call(
    conn: Conn,
    rehearsal_id: int,
    person_id: int,
    *,
    actor: str,
    role_id: int | None = None,
    call_time: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> RehearsalCall:
    rehearsal = get_rehearsal(conn, rehearsal_id)
    person = get_person(conn, person_id)
    if not person.active:
        raise conflict("person_inactive", "an inactive person takes no calls")
    if role_id is not None:
        role = get_role(conn, role_id)
        if role.production_id != rehearsal.production_id:
            raise conflict("role_wrong_production", "role belongs to another production")
    cleaned = clean_fields(values, _SPECS, partial=False)
    _check_not_double_booked(conn, rehearsal_id, person_id)
    row = {
        **cleaned,
        "rehearsal_id": rehearsal_id,
        "person_id": person_id,
        "role_id": role_id,
        "call_time": parse_time("call_time", call_time) if call_time else rehearsal.starts_at,
        "status": "called",
        "arrived_at": None,
    }
    return _CALLS.create(conn, row, actor, now)


def _attendance_guard(
    _conn: Conn, _call: RehearsalCall, status: str, extra: dict[str, Any]
) -> None:
    arrived = extra.pop("arrived_at", None)
    reason = extra.pop("absence_reason", None)
    if status in ("attended", "late"):
        if arrived:
            extra["arrived_at"] = parse_time("arrived_at", arrived)
    elif arrived:
        raise conflict("arrival_without_attendance", "only attended calls carry an arrival")
    if status in ("absent", "excused") and reason:
        extra["absence_reason"] = str(reason).strip()[:300]


set_call_status = status_setter(
    "rehearsal_calls",
    "rehearsal_call",
    get_call,
    STATUSES,
    TRANSITIONS,
    guard=_attendance_guard,
)
update_call = _CALLS.updater(_SPECS)


def call_sheet(conn: Conn, rehearsal_id: int) -> list[dict[str, Any]]:
    """Everyone called to one rehearsal, in call-time order."""
    get_rehearsal(conn, rehearsal_id)
    return query_dicts(
        conn,
        """
        SELECT c.id AS call_id, p.code AS person_code, p.name AS person_name,
               r.name AS role_name, c.call_time, c.status, c.arrived_at,
               c.absence_reason
        FROM rehearsal_calls c
        JOIN people p ON p.id = c.person_id
        LEFT JOIN roles r ON r.id = c.role_id
        WHERE c.rehearsal_id = ?
        ORDER BY c.call_time, p.name
        """,
        (rehearsal_id,),
    )


def person_calls(conn: Conn, person_id: int) -> list[dict[str, Any]]:
    """A person's rehearsal calls across productions, by date."""
    get_person(conn, person_id)
    return query_dicts(
        conn,
        """
        SELECT c.id AS call_id, pr.code AS production_code,
               rh.rehearsal_on, rh.starts_at, rh.ends_at, rh.venue,
               c.call_time, c.status
        FROM rehearsal_calls c
        JOIN rehearsals rh ON rh.id = c.rehearsal_id
        JOIN productions pr ON pr.id = rh.production_id
        WHERE c.person_id = ?
        ORDER BY rh.rehearsal_on, rh.starts_at
        """,
        (person_id,),
    )


def attendance_summary(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Call counts by attendance status for one production."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT c.status, COUNT(*) AS calls,
               COUNT(DISTINCT c.person_id) AS people
        FROM rehearsal_calls c
        JOIN rehearsals rh ON rh.id = c.rehearsal_id
        WHERE rh.production_id = ?
        GROUP BY c.status
        ORDER BY c.status
        """,
        (production_id,),
    )


def rehearsal_hours(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Attended minutes per person; late calls count in full."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT p.code AS person_code, p.name AS person_name,
               COUNT(*) AS attended_calls,
               SUM(CAST((strftime('%s', rh.rehearsal_on || ' ' || rh.ends_at)
                   - strftime('%s', rh.rehearsal_on || ' ' || rh.starts_at))
                   / 60 AS INTEGER)) AS minutes
        FROM rehearsal_calls c
        JOIN rehearsals rh ON rh.id = c.rehearsal_id
        JOIN people p ON p.id = c.person_id
        WHERE rh.production_id = ? AND c.status IN ('attended', 'late')
        GROUP BY p.id, p.code, p.name
        ORDER BY minutes DESC, p.name
        """,
        (production_id,),
    )
