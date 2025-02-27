"""CLI leaves for musician engagements and calls."""

from __future__ import annotations

from promptbook import musicians
from promptbook.cli_register import stateful_leaves
from promptbook.cli_report_leaves import plain_report_leaf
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
