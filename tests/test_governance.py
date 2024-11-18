"""Board meetings and actions."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, raises_code
from promptbook.governance import (
    BoardMeeting,
    actions_by_owner,
    assign_action,
    list_actions,
    meeting_attendance,
    overdue_actions,
    schedule_meeting,
    set_action_status,
    set_meeting_status,
)


def _meeting(conn: sqlite3.Connection) -> BoardMeeting:
    return act(
        schedule_meeting,
        conn,
        code="BRD-2027-03",
        title="March Board",
        meeting_on="2027-03-10",
        chair="Chair Person",
        quorum_required=4,
    )


def test_meeting_needs_quorum_to_be_held(db: sqlite3.Connection) -> None:
    march = _meeting(db)
    with raises_code("meeting_no_quorum"):
        act(set_meeting_status, db, march.id, status="held", attendees_count=3)
    held = act(
        set_meeting_status,
        db,
        march.id,
        status="held",
        attendees_count=6,
    )
    assert held.attendees_count == 6
    attendance = meeting_attendance(
        db,
        since="2027-03-01",
        until="2027-03-31",
    )
    assert attendance[0]["quorum_headroom"] == 2
    assert meeting_attendance(db, since="2027-04-01", until="2027-04-30") == []
