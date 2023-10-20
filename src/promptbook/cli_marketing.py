"""Marketing CLI leaves."""

from __future__ import annotations

from promptbook import marketing
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import (
    child_leaves,
    id_report_leaf,
    stateful_leaves,
)
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf, args_with

_CAMPAIGN: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("budget_cents", "text", None),
    NOTES,
)

CAMPAIGN_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="campaign",
    specs=_CAMPAIGN,
    creator=marketing.create_campaign,
    lister=marketing.list_campaigns,
    getter=marketing.get_campaign,
    updater=marketing.update_campaign,
    setter=marketing.set_campaign_status,
    statuses=marketing.CAMPAIGN_STATUSES,
    list_fields=("id", "code", "name", "status", "budget_cents"),
    add_specs=(
        ("starts_on", "text", None),
        ("ends_on", "text", None),
        ("production_id", "int", None),
    ),
    add_required=("starts_on", "ends_on", "code", "name"),
    extra=(
        id_report_leaf(
            "channels",
            "spend per channel",
            marketing.channel_report,
            ("channel", "entries", "spent_cents", "attributed_cents"),
        ),
        (
            "summary",
            "campaign budget summary",
            lambda a, c: marketing.campaign_summary(_conn(c), a.id),
            args_with((("id", "int", None),), required=("id",)),
        ),
    ),
)
