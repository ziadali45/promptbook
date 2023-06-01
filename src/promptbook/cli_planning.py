"""CLI leaves for budgets, planning, risks, and rights."""

from __future__ import annotations

from promptbook import budgets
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
