"""Auditions: sessions, auditionees, scores, and decisions.

A session belongs to a production and optionally one role.
Auditionees book into a session up to its capacity; a score
and a casting decision can only be recorded once the panel
has actually seen the auditionee.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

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
