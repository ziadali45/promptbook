"""CLI leaves for utility meters and readings."""

from __future__ import annotations

from promptbook import utilities
from promptbook.cli_register import stateful_leaves
from promptbook.cli_report_leaves import plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_METER: tuple[ArgSpec, ...] = (
    CODE,
    ("kind", "text", None),
    ("unit", "text", None),
    ("supplier", "text", None),
    ("account_reference", "text", None),
    NOTES,
)

METER_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="utility meter",
    specs=_METER,
    creator=utilities.install_meter,
    lister=utilities.list_meters,
    getter=utilities.get_meter,
    updater=utilities.update_meter,
    statuses=utilities.METER_STATUSES,
    setter=utilities.set_meter_status,
    list_fields=("id", "code", "kind", "unit", "supplier", "last_reading", "status"),
    add_specs=(("venue_id", "int", None), ("last_read_on", "text", None)),
    add_required=("code", "kind", "unit"),
    extra=(
        plain_report_leaf(
            "by-kind",
            "utility meters grouped by kind",
            utilities.meters_by_kind,
            ("kind", "meters", "active_meters", "latest_read_on"),
        ),
    ),
)
