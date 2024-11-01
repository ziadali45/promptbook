"""CLI leaves for music works and royalty usages."""

from __future__ import annotations

from promptbook import music
from promptbook.cli_register import child_leaves, register_family_leaves
from promptbook.cli_report_leaves import as_of_report_leaf, plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_WORK: tuple[ArgSpec, ...] = (
    CODE,
    ("title", "text", None),
    ("composer", "text", None),
    ("publisher", "text", None),
    ("royalty_bp", "int", None),
    ("duration_minutes", "int", None),
    NOTES,
)

WORK_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="music work",
    specs=_WORK,
    creator=music.create_work,
    lister=music.list_works,
    getter=music.get_work,
    updater=music.update_work,
    set_active=music.set_work_active,
    list_fields=("id", "code", "title", "composer", "royalty_bp", "active"),
    add_required=("code", "title", "composer"),
    extra=(
        plain_report_leaf(
            "royalties",
            "royalties by production",
            music.royalties_by_production,
            ("production_code", "usages", "gross_cents", "royalty_cents", "paid_cents"),
        ),
    ),
)

_USAGE: tuple[ArgSpec, ...] = (("gross_cents", "text", None), NOTES)

USAGE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="music usage",
    specs=_USAGE,
    creator=music.record_usage,
    lister=music.list_usages,
    getter=music.get_usage,
    updater=music.update_usage,
    statuses=music.USAGE_STATUSES,
    setter=music.set_usage_status,
    list_fields=("id", "production_id", "used_on", "gross_cents", "royalty_cents", "status"),
    add_specs=(
        ("production_id", "int", None),
        ("performance_id", "int", None),
        ("used_on", "text", None),
    ),
    add_required=("production_id", "used_on"),
    extra=(
        as_of_report_leaf(
            "unpaid",
            "unpaid music royalties",
            music.unpaid_royalties,
            ("usage_id", "work_code", "composer", "used_on", "royalty_cents"),
        ),
    ),
)
