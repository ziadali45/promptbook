"""CLI leaves for board meetings and actions."""

from __future__ import annotations

from promptbook import governance
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import (
    as_of_report_leaf,
    plain_report_leaf,
    window_report_leaf,
)
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_MEETING: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("chair", "text", None),
    ("quorum_required", "int", None),
    ("attendees_count", "int", None),
    NOTES,
)

MEETING_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="board meeting",
    specs=_MEETING,
    creator=governance.schedule_meeting,
    lister=governance.list_meetings,
    getter=governance.get_meeting,
    updater=governance.update_meeting,
    statuses=governance.MEETING_STATUSES,
    setter=governance.set_meeting_status,
    list_fields=("id", "code", "title", "meeting_on", "attendees_count", "status"),
    add_specs=(("meeting_on", "text", None),),
    add_required=("code", "title", "meeting_on"),
    status_specs=(("attendees_count", "int", None),),
    extra=(
        window_report_leaf(
            "attendance",
            "held meetings and quorum headroom",
            governance.meeting_attendance,
            ("meeting_id", "code", "meeting_on", "attendees_count", "quorum_headroom"),
        ),
    ),
)

_ACTION: tuple[ArgSpec, ...] = (
    ("owner", "text", None),
    ("action", "text", None),
    NOTES,
)

BOARD_ACTION_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="board action",
    specs=_ACTION,
    creator=governance.assign_action,
    lister=governance.list_actions,
    getter=governance.get_action,
    updater=governance.update_action,
    statuses=governance.ACTION_STATUSES,
    setter=governance.set_action_status,
    list_fields=("id", "owner", "action", "due_on", "completed_on", "status"),
    add_specs=(("due_on", "text", None),),
    add_required=("owner", "action"),
    status_specs=(("completed_on", "text", None),),
    extra=(
        as_of_report_leaf(
            "overdue",
            "open board actions past due",
            governance.overdue_actions,
            ("action_id", "meeting_code", "owner", "due_on", "days_overdue"),
        ),
        plain_report_leaf(
            "owners",
            "board actions by owner",
            governance.actions_by_owner,
            ("owner", "actions", "open_actions", "done_actions"),
        ),
    ),
)
