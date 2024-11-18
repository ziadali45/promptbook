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
