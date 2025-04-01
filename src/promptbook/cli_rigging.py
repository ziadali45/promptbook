"""CLI leaves for rigging systems and inspections."""

from __future__ import annotations

from promptbook import rigging
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import action_leaf, plain_report_leaf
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


_INSPECTION: tuple[ArgSpec, ...] = (
    ("inspector", "text", None),
    ("load_tested_kg", "int", None),
    ("result", "choice", rigging.INSPECTION_RESULTS),
    NOTES,
)

INSPECTION_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="rigging inspection",
    specs=_INSPECTION,
    creator=rigging.schedule_inspection,
    lister=rigging.list_inspections,
    getter=rigging.get_inspection,
    updater=rigging.update_inspection,
    statuses=rigging.INSPECTION_STATUSES,
    setter=rigging.set_inspection_status,
    list_fields=("id", "inspected_on", "inspector", "load_tested_kg", "result", "status"),
    add_specs=(("inspected_on", "text", None), ("next_due_on", "text", None)),
    add_required=("inspector", "inspected_on"),
    extra=(
        action_leaf(
            "complete",
            "complete a rigging inspection",
            rigging.complete_inspection,
            (),
        ),
        plain_report_leaf(
            "by-result",
            "rigging inspections grouped by result",
            rigging.inspections_by_result,
            ("result", "inspections", "systems", "heaviest_test_kg"),
        ),
    ),
)
