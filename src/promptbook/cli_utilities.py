"""CLI leaves for utility meters and readings."""

from __future__ import annotations

from promptbook import utilities
from promptbook.cli_register import child_leaves, stateful_leaves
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

_READING: tuple[ArgSpec, ...] = (
    ("reading_value", "int", None),
    ("cost_cents", "text", None),
    NOTES,
)

READING_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="meter reading",
    specs=_READING,
    creator=utilities.record_reading,
    lister=utilities.list_readings,
    getter=utilities.get_reading,
    updater=utilities.update_reading,
    statuses=utilities.READING_STATUSES,
    setter=utilities.set_reading_status,
    list_fields=("id", "read_on", "reading_value", "usage_units", "cost_cents", "status"),
    add_specs=(("read_on", "text", None),),
    add_required=("reading_value", "read_on"),
    extra=(
        plain_report_leaf(
            "by-supplier",
            "meter usage grouped by supplier",
            utilities.usage_by_supplier,
            ("supplier", "kind", "readings", "usage_units", "cost_cents", "disputed_readings"),
        ),
    ),
)
