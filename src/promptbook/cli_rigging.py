"""CLI leaves for rigging systems and inspections."""

from __future__ import annotations

from promptbook import rigging
from promptbook.cli_register import stateful_leaves
from promptbook.cli_report_leaves import plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_SYSTEM: tuple[ArgSpec, ...] = (
    CODE,
    ("name", "text", None),
    ("load_capacity_kg", "int", None),
    NOTES,
)

SYSTEM_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="rigging system",
    specs=_SYSTEM,
    creator=rigging.install_system,
    lister=rigging.list_systems,
    getter=rigging.get_system,
    updater=rigging.update_system,
    statuses=rigging.SYSTEM_STATUSES,
    setter=rigging.set_system_status,
    list_fields=("id", "code", "name", "load_capacity_kg", "next_inspection_on", "status"),
    add_specs=(
        ("venue_id", "int", None),
        ("production_id", "int", None),
        ("installed_on", "text", None),
        ("last_inspection_on", "text", None),
        ("next_inspection_on", "text", None),
    ),
    add_required=("code", "name"),
    extra=(
        plain_report_leaf(
            "by-status",
            "rigging systems grouped by status",
            rigging.systems_by_status,
            ("status", "systems", "capacity_kg", "unscheduled", "earliest_due_on"),
        ),
    ),
)
