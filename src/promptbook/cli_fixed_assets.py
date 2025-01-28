"""CLI leaves for fixed assets and depreciation entries."""

from __future__ import annotations

from promptbook import fixed_assets
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import (
    action_leaf,
    as_of_report_leaf,
    plain_report_leaf,
)
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_ASSET: tuple[ArgSpec, ...] = (
    CODE,
    ("name", "text", None),
    ("category", "choice", fixed_assets.ASSET_CATEGORIES),
    ("location", "text", None),
    ("cost_cents", "text", None),
    ("residual_cents", "text", None),
    ("useful_life_months", "text", None),
    NOTES,
)

ASSET_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="fixed asset",
    specs=_ASSET,
    creator=fixed_assets.create_asset,
    lister=fixed_assets.list_assets,
    getter=fixed_assets.get_asset,
    updater=fixed_assets.update_asset,
    statuses=fixed_assets.ASSET_STATUSES,
    setter=fixed_assets.set_asset_status,
    list_fields=(
        "id",
        "code",
        "name",
        "category",
        "acquired_on",
        "cost_cents",
        "accumulated_cents",
        "status",
    ),
    add_specs=(
        ("production_id", "int", None),
        ("acquired_on", "text", None),
    ),
    add_required=("code", "name", "acquired_on", "cost_cents"),
    status_specs=(("disposed_on", "text", None),),
    extra=(
        plain_report_leaf(
            "register",
            "fixed asset register by category",
            fixed_assets.register_by_category,
            (
                "category",
                "status",
                "assets",
                "cost_cents",
                "accumulated_cents",
                "book_value_cents",
            ),
        ),
        as_of_report_leaf(
            "due",
            "assets carrying depreciable value",
            fixed_assets.depreciation_due,
            (
                "asset_id",
                "asset_code",
                "category",
                "depreciable_cents",
                "last_period_on",
                "days_since_entry",
            ),
        ),
    ),
)

_ENTRY: tuple[ArgSpec, ...] = (
    ("amount_cents", "text", None),
    ("method", "choice", fixed_assets.DEPRECIATION_METHODS),
    NOTES,
)

ENTRY_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="depreciation entry",
    specs=_ENTRY,
    creator=fixed_assets.post_entry,
    lister=fixed_assets.list_entries,
    getter=fixed_assets.get_entry,
    updater=fixed_assets.update_entry,
    statuses=fixed_assets.ENTRY_STATUSES,
    list_fields=("id", "asset_id", "period_on", "amount_cents", "method", "status"),
    add_specs=(("period_on", "text", None),),
    add_required=("period_on", "amount_cents"),
    extra=(
        action_leaf(
            "reverse",
            "reverse a posted depreciation entry",
            fixed_assets.reverse_entry,
            (),
            required=(),
        ),
    ),
)
