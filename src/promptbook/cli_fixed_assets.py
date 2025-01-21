"""CLI leaves for fixed assets and depreciation entries."""

from __future__ import annotations

from promptbook import fixed_assets
from promptbook.cli_register import stateful_leaves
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
)
