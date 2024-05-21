"""Auditions: sessions, auditionees, scores, and decisions.

A session belongs to a production and optionally one role.
Auditionees book into a session up to its capacity; a score
and a casting decision can only be recorded once the panel
has actually seen the auditionee.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.roles import get_role
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

SESSION_STATUSES = ("scheduled", "open", "closed", "cancelled")
SESSION_TRANSITIONS = {
    "scheduled": ("open", "cancelled"),
    "open": ("closed", "cancelled"),
    "closed": (),
    "cancelled": ("scheduled",),
}


@dataclass(frozen=True)
class AuditionSession(TimestampedRecord):
    production_id: int
    role_id: int | None
    session_on: str
    starts_at: str
    ends_at: str
    venue: str
    panel: str
    capacity: int
    status: str
    notes: str


_SESSIONS = Family("audition_sessions", AuditionSession, "audition_session")
_SESSION_SPECS: dict[str, FieldSpec] = {
    "venue": ("optional_text", 160),
    "panel": ("optional_text", 200),
    "capacity": ("int", (1, 500, False)),
    "notes": ("optional_text", 500),
}
get_session = _SESSIONS.get
update_session = _SESSIONS.updater(_SESSION_SPECS)
set_session_status = status_setter(
    "audition_sessions", "audition_session", get_session, SESSION_STATUSES, SESSION_TRANSITIONS
)
list_sessions = _SESSIONS.child_lister(
    get_production, "production_id", "session_on", SESSION_STATUSES
)


def create_session(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    session_on: str,
    starts_at: str,
    ends_at: str,
    role_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> AuditionSession:
    """Schedule a session; the window must run forwards."""
    get_production(conn, production_id)
    if role_id is not None:
        role = get_role(conn, role_id)
        if role.production_id != production_id:
            raise conflict("audition_role_mismatch", "role belongs to another production")
    cleaned = clean_fields(values, _SESSION_SPECS, partial=False)
    start = parse_time("starts_at", starts_at)
    finish = parse_time("ends_at", ends_at)
    if finish <= start:
        raise conflict("audition_window_invalid", "session must end after it starts")
    row = {
        **cleaned,
        "production_id": production_id,
        "role_id": role_id,
        "session_on": parse_date("session_on", session_on).isoformat(),
        "starts_at": start,
        "ends_at": finish,
        "capacity": cleaned.get("capacity") or 12,
        "status": "scheduled",
    }
    return _SESSIONS.create(conn, row, actor, now)


AUDITIONEE_STATUSES = ("booked", "seen", "no_show", "withdrawn")
AUDITIONEE_TRANSITIONS = {
    "booked": ("seen", "no_show", "withdrawn"),
    "seen": (),
    "no_show": ("booked",),
    "withdrawn": ("booked",),
}
DECISIONS = ("pending", "offered", "reserve", "rejected")


@dataclass(frozen=True)
class Auditionee(TimestampedRecord):
    session_id: int
    person_id: int | None
    name: str
    email: str
    slot_at: str
    status: str
    score: int | None
    decision: str
    notes: str


_AUDITIONEES = Family("auditionees", Auditionee, "auditionee")
_AUDITIONEE_SPECS: dict[str, FieldSpec] = {
    "name": ("text", 160),
    "email": ("optional_text", 200),
    "notes": ("optional_text", 500),
}
get_auditionee = _AUDITIONEES.get
update_auditionee = _AUDITIONEES.updater(_AUDITIONEE_SPECS)
set_auditionee_status = status_setter(
    "auditionees", "auditionee", get_auditionee, AUDITIONEE_STATUSES, AUDITIONEE_TRANSITIONS
)
list_auditionees = _AUDITIONEES.child_lister(
    get_session, "session_id", "slot_at", AUDITIONEE_STATUSES
)


def book_auditionee(
    conn: Conn,
    session_id: int,
    *,
    actor: str,
    slot_at: str = "",
    person_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Auditionee:
    """Book an auditionee; a full or cancelled session refuses."""
    cleaned = clean_fields(values, _AUDITIONEE_SPECS, partial=False)
    require_present(cleaned, "auditionee", "name")
    slot = parse_time("slot_at", slot_at) if slot_at else ""
    with mutation(conn, actor, now):
        session = get_session(conn, session_id)
        if session.status in ("closed", "cancelled"):
            raise conflict("audition_session_closed", "session is not taking bookings")
        if slot and not session.starts_at <= slot < session.ends_at:
            raise conflict("audition_slot_outside", "slot falls outside the session window")
        booked = query_dicts(
            conn,
            "SELECT COUNT(*) AS taken FROM auditionees WHERE session_id = ? AND status = 'booked'",
            (session_id,),
        )[0]
        if int(booked["taken"]) >= session.capacity:
            raise conflict("audition_session_full", "session is at capacity")
        row = {
            **cleaned,
            "session_id": session_id,
            "person_id": person_id,
            "slot_at": slot,
            "status": "booked",
            "decision": "pending",
        }
        return _AUDITIONEES.create(conn, row, actor, now)


def record_score(
    conn: Conn,
    auditionee_id: int,
    *,
    actor: str,
    score: int,
    now: Stamp = None,
) -> Auditionee:
    """Score an auditionee the panel has seen, 0 to 100."""
    if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 100:
        raise conflict("audition_score_invalid", "score must be an integer 0..100")
    with mutation(conn, actor, now) as (_actor, stamp):
        hopeful = get_auditionee(conn, auditionee_id)
        if hopeful.status != "seen":
            raise conflict("audition_not_seen", "only a seen auditionee can be scored")
        update_row(conn, "auditionees", auditionee_id, {"score": score, "updated_at": stamp})
        return get_auditionee(conn, auditionee_id)


def record_decision(
    conn: Conn,
    auditionee_id: int,
    *,
    actor: str,
    decision: str,
    now: Stamp = None,
) -> Auditionee:
    """Record the casting decision for a seen auditionee."""
    if decision not in DECISIONS or decision == "pending":
        raise conflict("audition_decision_invalid", f"unknown decision {decision}")
    with mutation(conn, actor, now) as (_actor, stamp):
        hopeful = get_auditionee(conn, auditionee_id)
        if hopeful.status != "seen":
            raise conflict("audition_not_seen", "only a seen auditionee gets a decision")
        update_row(
            conn,
            "auditionees",
            auditionee_id,
            {"decision": decision, "updated_at": stamp},
        )
        return get_auditionee(conn, auditionee_id)


def session_summary(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Booked, seen, and offered counts per session."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT s.id AS session_id, s.session_on, s.capacity, s.status,
               COUNT(a.id) AS auditionees,
               COALESCE(SUM(a.status = 'seen'), 0) AS seen,
               COALESCE(SUM(a.decision = 'offered'), 0) AS offered,
               COALESCE(SUM(a.decision = 'reserve'), 0) AS reserves
        FROM audition_sessions s
        LEFT JOIN auditionees a ON a.session_id = s.id
        WHERE s.production_id = ?
        GROUP BY s.id, s.session_on, s.capacity, s.status
        ORDER BY s.session_on, s.id
        """,
        (production_id,),
    )


def decision_board(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Seen auditionees ranked by score for one production."""
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT a.id AS auditionee_id, a.name, a.score, a.decision,
               s.session_on, r.name AS role_name
        FROM auditionees a
        JOIN audition_sessions s ON s.id = a.session_id
        LEFT JOIN roles r ON r.id = s.role_id
        WHERE s.production_id = ? AND a.status = 'seen'
        ORDER BY a.score DESC, a.name
        """,
        (production_id,),
    )
