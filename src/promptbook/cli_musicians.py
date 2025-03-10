"""CLI leaves for musician engagements and calls."""

from __future__ import annotations

from promptbook import musicians
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import action_leaf, plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_ENGAGEMENT: tuple[ArgSpec, ...] = (
    CODE,
    ("instrument", "text", None),
    ("chair_number", "int", None),
    ("fee_cents", "text", None),
    NOTES,
)

ENGAGEMENT_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="musician engagement",
    specs=_ENGAGEMENT,
    creator=musicians.engage_musician,
    lister=musicians.list_engagements,
    getter=musicians.get_engagement,
    updater=musicians.update_engagement,
    statuses=musicians.ENGAGEMENT_STATUSES,
    setter=musicians.set_engagement_status,
    list_fields=("id", "code", "instrument", "starts_on", "fee_cents", "paid_cents", "status"),
    add_specs=(
        ("person_id", "int", None),
        ("production_id", "int", None),
        ("starts_on", "text", None),
        ("ends_on", "text", None),
    ),
    add_required=("code", "instrument", "person_id", "production_id", "starts_on", "ends_on"),
    extra=(
        plain_report_leaf(
            "fees",
            "engagement fees by instrument",
            musicians.engagement_fees,
            ("instrument", "engagements", "fee_cents", "paid_cents", "outstanding_cents"),
        ),
    ),
)


_CALL: tuple[ArgSpec, ...] = (
    ("fee_cents", "text", None),
    ("doubling_instrument", "text", None),
    NOTES,
)

CALL_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="musician call",
    specs=_CALL,
    creator=musicians.book_call,
    lister=musicians.list_calls,
    getter=musicians.get_call,
    updater=musicians.update_call,
    statuses=musicians.CALL_STATUSES,
    setter=musicians.set_call_status,
    list_fields=("id", "call_on", "fee_cents", "doubling_instrument", "status"),
    add_specs=(("performance_id", "int", None), ("call_on", "text", None)),
    add_required=("call_on",),
    extra=(
        action_leaf("settle", "settle a played musician call", musicians.settle_call, ()),
        plain_report_leaf(
            "by-instrument",
            "musician calls grouped by instrument",
            musicians.calls_by_instrument,
            ("instrument", "calls", "played_unpaid", "paid_calls", "paid_cents"),
        ),
    ),
)
