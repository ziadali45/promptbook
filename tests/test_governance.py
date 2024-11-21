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


def test_actions_need_owner_and_sane_due_date(db: sqlite3.Connection) -> None:
    march = _meeting(db)
    budget_action = act(
        assign_action,
        db,
        march.id,
        owner="Finance Lead",
        action="Circulate draft budget",
        due_on="2027-03-20",
    )
    assert budget_action.status == "open"
    with raises_code("action_due_before_meeting"):
        act(
            assign_action,
            db,
            march.id,
            owner="Finance Lead",
            action="Impossible deadline",
            due_on="2027-03-01",
        )
    with raises_code("action_completed_on_required"):
        act(set_action_status, db, budget_action.id, status="done")
    done = act(
        set_action_status,
        db,
        budget_action.id,
        status="done",
        completed_on="2027-03-18",
    )
    assert done.completed_on == "2027-03-18"
    assert len(list_actions(db, march.id).items) == 1


def test_overdue_and_owner_reports(db: sqlite3.Connection) -> None:
    march = _meeting(db)
    act(
        assign_action,
        db,
        march.id,
        owner="Finance Lead",
        action="Circulate draft budget",
        due_on="2027-03-20",
    )
    act(
        assign_action,
        db,
        march.id,
        owner="Finance Lead",
        action="Book audit meeting",
        due_on="2027-04-01",
    )
    overdue = overdue_actions(db, as_of="2027-03-25")
    assert overdue[0]["days_overdue"] == 5
    owners = actions_by_owner(db)
    assert owners[0]["open_actions"] == 2
    assert owners[0]["done_actions"] == 0
    act(set_meeting_status, db, march.id, status="cancelled")
    with raises_code("meeting_cancelled"):
        act(
            assign_action,
            db,
            march.id,
            owner="Chair Person",
            action="Too late",
        )


def test_board_cli_round_trip(cli: CliRunner) -> None:
    meeting = cli.ok(
        "board-meetings",
        "add",
        "--code",
        "BRD-CLI",
        "--title",
        "Cli Board",
        "--meeting-on",
        "2027-03-10",
        "--quorum-required",
        "3",
    )
    refused = cli.fails(
        1,
        "board-meetings",
        "status",
        "--id",
        str(meeting["id"]),
        "--status",
        "held",
        "--attendees-count",
        "2",
    )
    assert refused["error"] == "meeting_no_quorum"
    held = cli.ok(
        "board-meetings",
        "status",
        "--id",
        str(meeting["id"]),
        "--status",
        "held",
        "--attendees-count",
        "5",
    )
    assert held["status"] == "held"
    action = cli.ok(
        "board-actions",
        "add",
        "--id",
        str(meeting["id"]),
        "--owner",
        "Finance Lead",
        "--action",
        "Circulate budget",
        "--due-on",
        "2027-03-20",
    )
    assert action["status"] == "open"
    owners = cli.ok("board-actions", "owners")
    assert owners["items"][0]["open_actions"] == 1
