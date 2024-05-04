"""CLI leaves for budgets, planning, risks, and rights."""

from __future__ import annotations

from promptbook import assignments, budgets, planning, risks
from promptbook.cli_register import child_leaves
from promptbook.cli_report_leaves import id_report_leaf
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

_RISK: tuple[ArgSpec, ...] = (
    ("title", "text", None),
    ("likelihood", "int", None),
    ("impact", "int", None),
    ("mitigation", "text", None),
    NOTES,
)

RISK_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="risk",
    specs=_RISK,
    creator=risks.create_risk,
    lister=risks.list_risks,
    getter=risks.get_risk,
    updater=risks.update_risk,
    statuses=risks.STATUSES,
    setter=risks.set_risk_status,
    list_fields=("id", "title", "likelihood", "impact", "status"),
    add_specs=(("owner_id", "int", None),),
    add_required=("title",),
    extra=(
        id_report_leaf(
            "top",
            "open risks by score",
            risks.top_risks,
            ("risk_id", "title", "score", "status", "owner_name"),
        ),
    ),
)

_DECISION: tuple[ArgSpec, ...] = (
    ("decision", "text", None),
    ("decided_by", "text", None),
    ("rationale", "text", None),
    NOTES,
)

DECISION_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="decision",
    specs=_DECISION,
    creator=risks.create_decision,
    lister=risks.list_decisions,
    getter=risks.get_decision,
    updater=risks.update_decision,
    list_fields=("id", "decided_on", "decision", "decided_by"),
    add_specs=(("decided_on", "text", None),),
    add_required=("decision", "decided_by", "decided_on"),
)

_ASSIGNMENT: tuple[ArgSpec, ...] = (
    ("responsibility", "choice", assignments.RESPONSIBILITIES),
    ("fee_cents", "text", None),
    NOTES,
)

ASSIGNMENT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="assignment",
    specs=_ASSIGNMENT,
    creator=assignments.create_assignment,
    lister=assignments.list_assignments,
    getter=assignments.get_assignment,
    updater=assignments.update_assignment,
    statuses=assignments.STATUSES,
    setter=assignments.set_assignment_status,
    list_fields=("id", "person_id", "responsibility", "fee_cents", "status"),
    add_specs=(
        ("person_id", "int", None),
        ("starts_on", "text", None),
        ("ends_on", "text", None),
    ),
    add_required=("responsibility", "person_id"),
    extra=(
        id_report_leaf(
            "team",
            "creative team",
            assignments.creative_team,
            ("assignment_id", "responsibility", "person_name", "fee_cents"),
        ),
    ),
)

_RIGHTS: tuple[ArgSpec, ...] = (
    ("rights_holder", "text", None),
    ("territory", "text", None),
    ("royalty_bp", "int", None),
    ("advance_cents", "text", None),
    NOTES,
)

RIGHTS_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="rights licence",
    specs=_RIGHTS,
    creator=assignments.create_rights,
    lister=assignments.list_rights,
    getter=assignments.get_rights,
    updater=assignments.update_rights,
    statuses=assignments.RIGHTS_STATUSES,
    setter=assignments.set_rights_status,
    list_fields=("id", "rights_holder", "royalty_bp", "status"),
    add_specs=(("starts_on", "text", None), ("ends_on", "text", None)),
    add_required=("rights_holder",),
    extra=(
        id_report_leaf(
            "royalty",
            "royalty due",
            assignments.royalty_due,
            ("licence_id", "rights_holder", "box_office_cents", "royalty_cents"),
        ),
    ),
)
