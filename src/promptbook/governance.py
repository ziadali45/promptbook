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


def schedule_meeting(
    conn: Conn,
    *,
    actor: str,
    meeting_on: str,
    now: Stamp = None,
    **values: Any,
) -> BoardMeeting:
    """Schedule a board meeting with its quorum."""
    meeting_values = clean_fields(values, _MEETING_SPECS, partial=False)
    require_present(meeting_values, "board_meeting", "code", "title")
    meeting_row = {
        **meeting_values,
        "meeting_on": parse_date("meeting_on", meeting_on).isoformat(),
        "quorum_required": meeting_values.get("quorum_required") or 3,
        "attendees_count": meeting_values.get("attendees_count") or 0,
        "status": "scheduled",
    }
    return _MEETINGS.create(conn, meeting_row, actor, now, unique_field="code")


def _meeting_guard(
    conn: Conn, meeting: BoardMeeting, target: str, extra: dict[str, Any]
) -> None:
    if target != "held":
        return
    attendees = extra.get("attendees_count", meeting.attendees_count)
    if attendees is None or int(attendees) < meeting.quorum_required:
        raise conflict(
            "meeting_no_quorum",
            "attendance did not meet the meeting quorum",
        )
    extra["attendees_count"] = int(attendees)


set_meeting_status = status_setter(
    "board_meetings",
    "board_meeting",
    get_meeting,
    MEETING_STATUSES,
    MEETING_TRANSITIONS,
    guard=_meeting_guard,
)

ACTION_STATUSES = ("open", "done", "deferred", "dropped")
ACTION_TRANSITIONS = {
    "open": ("done", "deferred", "dropped"),
    "deferred": ("open", "dropped"),
    "done": ("open",),
    "dropped": ("open",),
}


@dataclass(frozen=True)
class BoardAction(TimestampedRecord):
    meeting_id: int
    owner: str
    action: str
    due_on: str | None
    completed_on: str | None
    status: str
    notes: str


_ACTIONS = Family("board_actions", BoardAction, "board_action")
_ACTION_SPECS: dict[str, FieldSpec] = {
    "owner": ("text", 160),
    "action": ("text", 300),
    "notes": ("optional_text", 500),
}
get_action = _ACTIONS.get
update_action = _ACTIONS.updater(_ACTION_SPECS)
list_actions = _ACTIONS.child_lister(
    get_meeting, "meeting_id", "due_on", ACTION_STATUSES
)


def assign_action(
    conn: Conn,
    meeting_id: int,
    *,
    actor: str,
    due_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> BoardAction:
    """Assign a follow-up action from a meeting."""
    action_values = clean_fields(values, _ACTION_SPECS, partial=False)
    require_present(action_values, "board_action", "owner", "action")
    with mutation(conn, actor, now):
        meeting = get_meeting(conn, meeting_id)
        if meeting.status == "cancelled":
            raise conflict(
                "meeting_cancelled", "a cancelled meeting assigns no actions"
            )
        due_day = parse_date("due_on", due_on) if due_on else None
        if due_day is not None and due_day.isoformat() < meeting.meeting_on:
            raise conflict(
                "action_due_before_meeting",
                "an action cannot be due before its meeting",
            )
        action_row = {
            **action_values,
            "meeting_id": meeting_id,
            "due_on": due_day.isoformat() if due_day else None,
            "completed_on": None,
            "status": "open",
        }
        return _ACTIONS.create(conn, action_row, actor, now)


def _action_guard(
    conn: Conn, action: BoardAction, target: str, extra: dict[str, Any]
) -> None:
    if target == "done" and not extra.get("completed_on"):
        raise conflict(
            "action_completed_on_required",
            "completing an action needs its completion date",
        )
    if target == "open":
        extra["completed_on"] = None


set_action_status = status_setter(
    "board_actions",
    "board_action",
    get_action,
    ACTION_STATUSES,
    ACTION_TRANSITIONS,
    guard=_action_guard,
)


def overdue_actions(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Open board actions past their due date."""
    action_day = as_of_day(as_of)
    return query_dicts(
        conn,
        """
        SELECT a.id AS action_id, m.code AS meeting_code,
               a.owner, a.action, a.due_on, a.status,
               CAST(julianday(?) - julianday(a.due_on)
                    AS INTEGER) AS days_overdue
        FROM board_actions a
        JOIN board_meetings m ON m.id = a.meeting_id
        WHERE a.status IN ('open', 'deferred')
          AND a.due_on IS NOT NULL AND a.due_on < ?
        ORDER BY a.due_on, a.owner, a.id
        """,
        (action_day, action_day),
    )


def actions_by_owner(conn: Conn) -> list[dict[str, Any]]:
    """Open and completed board actions per owner."""
    return query_dicts(
        conn,
        """
        SELECT owner, COUNT(*) AS actions,
               SUM(CASE WHEN status IN ('open', 'deferred')
                        THEN 1 ELSE 0 END) AS open_actions,
               SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END)
                   AS done_actions
        FROM board_actions
        WHERE status != 'dropped'
        GROUP BY owner
        ORDER BY open_actions DESC, owner
        """,
    )


def meeting_attendance(
    conn: Conn, *, since: str, until: str
) -> list[dict[str, Any]]:
    """Held meetings and quorum headroom in a window."""
    board_start, board_end = window_days(since, until)
    return query_dicts(
        conn,
        """
        SELECT id AS meeting_id, code, title, meeting_on, chair,
               quorum_required, attendees_count,
               attendees_count - quorum_required AS quorum_headroom
        FROM board_meetings
        WHERE status = 'held'
          AND meeting_on BETWEEN ? AND ?
        ORDER BY meeting_on, code
        """,
        (board_start, board_end),
    )
