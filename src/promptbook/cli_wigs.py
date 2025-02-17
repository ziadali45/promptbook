"""CLI leaves for wig stock and wig fittings."""

from __future__ import annotations

from promptbook import wigs
from promptbook.cli_register import stateful_leaves
from promptbook.cli_report_leaves import plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_WIG: tuple[ArgSpec, ...] = (
    CODE,
    ("name", "text", None),
    ("style", "text", None),
    ("colour", "text", None),
    ("length_cm", "int", None),
    ("maker", "text", None),
    ("location", "text", None),
    ("cost_cents", "text", None),
    NOTES,
)

WIG_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="wig",
    specs=_WIG,
    creator=wigs.add_wig,
    lister=wigs.list_wigs,
    getter=wigs.get_wig,
    updater=wigs.update_wig,
    statuses=wigs.WIG_STATUSES,
    setter=wigs.set_wig_status,
    list_fields=("id", "code", "name", "style", "colour", "status"),
    add_specs=(("production_id", "int", None), ("acquired_on", "text", None)),
    add_required=("code", "name"),
    extra=(
        plain_report_leaf(
            "by-style",
            "wig stock grouped by style",
            wigs.wig_stock_by_style,
            ("style", "wigs", "in_stock", "in_use", "unavailable", "cost_cents"),
        ),
    ),
)
