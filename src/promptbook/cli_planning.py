"""CLI leaves for budgets, planning, risks, and rights."""

from __future__ import annotations

from promptbook import budgets, planning
from promptbook.cli_register import child_leaves, id_report_leaf
from promptbook.cli_specs import NOTES, ArgSpec, Leaf

_BUDGET: tuple[ArgSpec, ...] = (
    ("category", "choice", budgets.CATEGORIES),
    ("description", "text", None),
    ("planned_cents", "text", None),
    ("committed_cents", "text", None),
    ("actual_cents", "text", None),
    NOTES,
)

BUDGET_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="budget line",
    specs=_BUDGET,
    creator=budgets.create_line,
    lister=budgets.list_lines,
    getter=budgets.get_line,
    updater=budgets.update_line,
    statuses=budgets.STATUSES,
    setter=budgets.set_line_status,
    list_fields=("id", "category", "planned_cents", "actual_cents", "status"),
    add_required=("category",),
    status_specs=(("approved_by", "text", None),),
    extra=(
        id_report_leaf(
            "variance",
            "budget variance by category",
            budgets.budget_variance,
            (
                "category",
                "planned_cents",
                "committed_cents",
                "actual_cents",
                "variance_cents",
                "owing_cents",
            ),
        ),
    ),
)

_MILESTONE: tuple[ArgSpec, ...] = (("name", "text", None), NOTES)

MILESTONE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="milestone",
    specs=_MILESTONE,
    creator=planning.create_milestone,
    lister=planning.list_milestones,
    getter=planning.get_milestone,
    updater=planning.update_milestone,
    statuses=planning.MILESTONE_STATUSES,
    setter=planning.set_milestone_status,
    list_fields=("id", "name", "due_on", "status", "completed_on"),
    add_specs=(("due_on", "text", None), ("owner_id", "int", None)),
    add_required=("name", "due_on"),
    status_specs=(("completed_on", "text", None),),
)

_READINESS: tuple[ArgSpec, ...] = (
    ("area", "choice", planning.READINESS_AREAS),
    ("item", "text", None),
    NOTES,
)

READINESS_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="readiness item",
    specs=_READINESS,
    creator=planning.create_readiness,
    lister=planning.list_readiness,
    getter=planning.get_readiness,
    updater=planning.update_readiness,
    statuses=planning.READINESS_STATUSES,
    setter=planning.set_readiness_status,
    list_fields=("id", "area", "item", "status", "checked_by"),
    add_required=("area", "item"),
    status_specs=(("checked_by", "text", None), ("checked_on", "text", None)),
    extra=(
        id_report_leaf(
            "report",
            "readiness by area",
            planning.readiness_report,
            ("area", "items", "settled", "blocked", "ready_percent"),
        ),
    ),
)
