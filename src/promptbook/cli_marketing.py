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


_SPEND: tuple[ArgSpec, ...] = (
    ("channel", "choice", marketing.CHANNELS),
    ("amount_cents", "text", None),
    ("attributed_cents", "text", None),
    NOTES,
)
SPEND_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="campaign spend",
    specs=_SPEND,
    creator=marketing.record_spend,
    lister=marketing.list_campaign_spend,
    getter=marketing.get_campaign_spend,
    updater=marketing.update_campaign_spend,
    statuses=(),
    setter=None,
    list_fields=("id", "channel", "spent_on", "amount_cents"),
    add_specs=(("spent_on", "text", None),),
    add_required=("spent_on", "channel", "amount_cents"),
    add_name="record",
)

_PRESS: tuple[ArgSpec, ...] = (
    ("outlet", "text", None),
    ("reviewer", "text", None),
    ("seats", "int", None),
    ("quote", "text", None),
    NOTES,
)
PRESS_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="press invitation",
    specs=_PRESS,
    creator=marketing.invite_press,
    lister=marketing.list_press_invitations,
    getter=marketing.get_press_invitation,
    updater=marketing.update_press_invitation,
    statuses=marketing.PRESS_STATUSES,
    setter=marketing.set_press_invitation_status,
    list_fields=("id", "outlet", "reviewer", "seats", "status"),
    add_required=("outlet",),
    add_name="invite",
    extra=(
        (
            "quotes",
            "press quotes for a production",
            lambda a, c: list_result(
                marketing.press_quotes(_conn(c), a.id),
                ("outlet", "reviewer", "quote"),
            ),
            args_with((("id", "int", None),), required=("id",)),
        ),
    ),
)


_ASSET: tuple[ArgSpec, ...] = (
    CODE,
    ("kind", "choice", marketing.ASSET_KINDS),
    ("title", "text", None),
    ("approved_by", "text", None),
    NOTES,
)

ASSET_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="asset",
    specs=_ASSET,
    creator=marketing.create_asset,
    lister=marketing.list_assets,
    getter=marketing.get_asset,
    updater=marketing.update_asset,
    setter=marketing.set_asset_status,
    statuses=marketing.ASSET_STATUSES,
    list_fields=("id", "code", "kind", "title", "status"),
    add_specs=(("production_id", "int", None),),
    add_required=("code", "kind", "title"),
    status_specs=(("approved_by", "text", None),),
)
