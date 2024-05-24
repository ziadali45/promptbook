"""CLI leaves for company operations: auditions, payroll, vouchers."""

from __future__ import annotations

from promptbook import auditions
from promptbook.cli_core import actor_call, record_handler
from promptbook.cli_register import child_leaves
from promptbook.cli_report_leaves import id_report_leaf
from promptbook.cli_specs import ID, NAME, NOTES, ArgSpec, Leaf, args_with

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


_AUDITIONEE: tuple[ArgSpec, ...] = (
    NAME,
    ("email", "text", None),
    NOTES,
)

AUDITIONEE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="auditionee",
    specs=_AUDITIONEE,
    creator=auditions.book_auditionee,
    lister=auditions.list_auditionees,
    getter=auditions.get_auditionee,
    updater=auditions.update_auditionee,
    statuses=auditions.AUDITIONEE_STATUSES,
    setter=auditions.set_auditionee_status,
    list_fields=("id", "name", "slot_at", "status", "score", "decision"),
    add_specs=(("slot_at", "text", None), ("person_id", "int", None)),
    add_required=("name",),
    extra=(
        (
            "score",
            "score a seen auditionee",
            record_handler(lambda a, c: actor_call(auditions.record_score, c, a.id, score=a.score)),
            args_with((("score", "int", None),), ID, required=("id", "score")),
        ),
        (
            "decide",
            "record a casting decision",
            record_handler(
                lambda a, c: actor_call(auditions.record_decision, c, a.id, decision=a.decision)
            ),
            args_with(
                (("decision", "choice", auditions.DECISIONS),),
                ID,
                required=("id", "decision"),
            ),
        ),
    ),
)
