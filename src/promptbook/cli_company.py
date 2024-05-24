"""CLI leaves for company operations: auditions, payroll, vouchers."""

from __future__ import annotations

from promptbook import auditions
from promptbook.cli_register import child_leaves
from promptbook.cli_report_leaves import id_report_leaf
from promptbook.cli_specs import NOTES, ArgSpec, Leaf

_SESSION: tuple[ArgSpec, ...] = (
    ("venue", "text", None),
    ("panel", "text", None),
    ("capacity", "int", None),
    NOTES,
)

SESSION_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="audition session",
    specs=_SESSION,
    creator=auditions.create_session,
    lister=auditions.list_sessions,
    getter=auditions.get_session,
    updater=auditions.update_session,
    statuses=auditions.SESSION_STATUSES,
    setter=auditions.set_session_status,
    list_fields=("id", "session_on", "starts_at", "ends_at", "venue", "capacity", "status"),
    add_specs=(
        ("session_on", "text", None),
        ("starts_at", "text", None),
        ("ends_at", "text", None),
        ("role_id", "int", None),
    ),
    add_required=("session_on", "starts_at", "ends_at"),
    extra=(
        id_report_leaf(
            "summary",
            "session counts for a production",
            auditions.session_summary,
            ("session_id", "session_on", "capacity", "auditionees", "seen", "offered"),
        ),
        id_report_leaf(
            "board",
            "decision board for a production",
            auditions.decision_board,
            ("auditionee_id", "name", "score", "decision", "role_name"),
        ),
    ),
)
