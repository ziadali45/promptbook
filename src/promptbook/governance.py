"""Board meetings, quorum, and follow-up actions.

A meeting can only be recorded as held when attendance
met its quorum; actions from a meeting carry an owner
and a due date so nothing agreed is lost.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import as_of_day, parse_date, window_days
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

MEETING_STATUSES = ("scheduled", "held", "cancelled")
MEETING_TRANSITIONS = {
    "scheduled": ("held", "cancelled"),
    "held": (),
    "cancelled": ("scheduled",),
}


@dataclass(frozen=True)
class BoardMeeting(TimestampedRecord):
    code: str
    title: str
    meeting_on: str
    chair: str
    quorum_required: int
    attendees_count: int
    status: str
    notes: str


_MEETINGS = Family("board_meetings", BoardMeeting, "board_meeting")
_MEETING_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "title": ("text", 200),
    "chair": ("optional_text", 160),
    "quorum_required": ("int", (1, 100, False)),
    "attendees_count": ("int", (0, 1000, False)),
    "notes": ("optional_text", 500),
}
get_meeting = _MEETINGS.get
update_meeting = _MEETINGS.updater(_MEETING_SPECS, unique_field="code")
list_meetings = _MEETINGS.lister(
    "meeting_on", {"status": MEETING_STATUSES}, active=False
)
