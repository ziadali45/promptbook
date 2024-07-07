"""CLI leaves for storage, keys, and sponsors.

Split from the operations leaves module at the asset seam:
workshops and literary leaves stay in ``cli_operations``.
"""

from __future__ import annotations

from promptbook import storage
from promptbook.cli_register import child_leaves, register_family_leaves
from promptbook.cli_report_leaves import plain_report_leaf
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf

_UNIT: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("location", "text", None),
    ("capacity_items", "int", None),
    ("monthly_cost_cents", "text", None),
    NOTES,
)

UNIT_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="storage unit",
    specs=_UNIT,
    creator=storage.create_unit,
    lister=storage.list_units,
    getter=storage.get_unit,
    updater=storage.update_unit,
    set_active=storage.set_unit_active,
    list_fields=("id", "code", "name", "location", "capacity_items", "active"),
    add_required=("code", "name"),
    extra=(
        plain_report_leaf(
            "summary",
            "storage unit summary",
            storage.unit_summary,
            ("unit_id", "code", "capacity_items", "held_items", "monthly_cost_cents"),
        ),
    ),
)

_ITEM: tuple[ArgSpec, ...] = (
    ("label", "text", None),
    ("quantity", "int", None),
    NOTES,
)

STORED_ITEM_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="stored item",
    specs=_ITEM,
    creator=storage.store_item,
    lister=storage.list_items,
    getter=storage.get_item,
    updater=storage.update_item,
    statuses=storage.ITEM_STATUSES,
    setter=storage.set_item_status,
    list_fields=("id", "label", "quantity", "stored_on", "status"),
    add_specs=(("stored_on", "text", None), ("production_id", "int", None)),
    add_required=("label", "stored_on"),
    status_specs=(("removed_on", "text", None),),
)
