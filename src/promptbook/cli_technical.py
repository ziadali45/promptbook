"""Technical CLI leaves."""

from __future__ import annotations

from promptbook import consumables, equipment, technical
from promptbook.cli_core import ArgSpec, Leaf
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import (
    as_of_report_leaf,
    child_leaves,
    plain_report_leaf,
    register_family_leaves,
    stateful_leaves,
)
from promptbook.cli_report_leaves import id_report_leaf
from promptbook.cli_specs import CODE, NAME, NOTES, args_with

_SET: tuple[ArgSpec, ...] = (CODE, NAME, ("location", "text", None), NOTES)

SET_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="set piece",
    specs=_SET,
    creator=technical.create_set_piece,
    lister=technical.list_set_pieces,
    getter=technical.get_set_piece,
    updater=technical.update_set_piece,
    statuses=technical.SET_STATUSES,
    setter=technical.set_set_piece_status,
    list_fields=("id", "code", "name", "status", "location"),
    add_required=("code", "name"),
)

_CUE: tuple[ArgSpec, ...] = (
    ("kind", "choice", technical.CUE_KINDS),
    ("number", "text", None),
    ("description", "text", None),
    ("standby_at", "text", None),
    NOTES,
)

CUE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="cue",
    specs=_CUE,
    creator=technical.create_cue,
    lister=technical.list_cues,
    getter=technical.get_cue,
    updater=technical.update_cue,
    statuses=technical.CUE_STATUSES,
    setter=technical.set_cue_status,
    list_fields=("id", "kind", "number", "description", "status"),
    add_required=("kind", "number"),
    extra=(
        id_report_leaf(
            "sheet",
            "cue sheet",
            technical.cue_sheet,
            ("cue_id", "kind", "number", "description", "status"),
        ),
    ),
)

_REPORT: tuple[ArgSpec, ...] = (
    ("reported_by", "text", None),
    ("house_count", "int", None),
    NOTES,
)

SHOW_REPORT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="show report",
    specs=_REPORT,
    creator=technical.create_show_report,
    lister=technical.list_show_reports,
    getter=technical.get_show_report,
    updater=technical.update_show_report,
    statuses=technical.REPORT_STATUSES,
    setter=technical.set_show_report_status,
    list_fields=("id", "reported_by", "house_count", "status"),
    add_specs=(("started_at", "text", None), ("ended_at", "text", None)),
    add_required=("reported_by",),
)


_EQUIPMENT: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("category", "choice", equipment.EQUIPMENT_CATEGORIES),
    ("condition", "choice", equipment.EQUIPMENT_CONDITIONS),
    ("location", "text", None),
    NOTES,
)

EQUIPMENT_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="equipment",
    specs=_EQUIPMENT,
    creator=equipment.create_equipment,
    lister=equipment.list_equipment,
    getter=equipment.get_equipment,
    updater=equipment.update_equipment,
    set_active=equipment.set_equipment_active,
    list_fields=("id", "code", "name", "category", "condition", "active"),
    add_required=("code", "name"),
    extra=(
        as_of_report_leaf(
            "overdue-checks",
            "equipment past its safety check date",
            equipment.overdue_checks,
            ("equipment_id", "code", "name", "next_due_on", "days_overdue"),
        ),
    ),
)

_CHECK: tuple[ArgSpec, ...] = (
    ("result", "choice", equipment.CHECK_RESULTS),
    ("checked_by", "text", None),
    NOTES,
)

CHECK_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="safety check",
    specs=_CHECK,
    creator=equipment.record_safety_check,
    lister=equipment.list_safety_checks,
    getter=equipment.get_safety_check,
    updater=equipment.update_safety_check,
    list_fields=("id", "checked_on", "result", "next_due_on"),
    add_specs=(("checked_on", "text", None), ("next_due_on", "text", None)),
    add_required=("checked_on", "result"),
    add_name="record",
)


_CONSUMABLE: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("stock", "int", None),
    ("reorder_level", "int", None),
    NOTES,
)

CONSUMABLE_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="consumable",
    specs=_CONSUMABLE,
    creator=consumables.create_consumable,
    lister=consumables.list_consumables,
    getter=consumables.get_consumable,
    updater=consumables.update_consumable,
    set_active=consumables.set_consumable_active,
    list_fields=("id", "code", "name", "stock", "reorder_level", "active"),
    add_required=("code", "name"),
    extra=(
        plain_report_leaf(
            "low-stock",
            "consumables at reorder level",
            consumables.low_stock,
            ("consumable_id", "code", "name", "stock", "reorder_level"),
        ),
        (
            "adjust",
            "adjust consumable stock",
            lambda a, c: consumables.adjust_stock(_conn(c), a.id, actor="cli", delta=a.delta),
            args_with(
                (("id", "int", None), ("delta", "int", None)),
                required=("id", "delta"),
            ),
        ),
    ),
)


_RISK: tuple[ArgSpec, ...] = (
    ("activity", "text", None),
    ("hazard", "text", None),
    ("likelihood", "int", None),
    ("impact", "int", None),
    ("controls", "text", None),
    NOTES,
)

RISK_ASSESSMENT_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="risk assessment",
    specs=_RISK,
    creator=consumables.create_risk_assessment,
    lister=consumables.list_risk_assessments,
    getter=consumables.get_risk_assessment,
    updater=consumables.update_risk_assessment,
    setter=consumables.set_risk_assessment_status,
    statuses=consumables.RISK_STATUSES,
    list_fields=("id", "activity", "likelihood", "impact", "status"),
    add_specs=(
        ("assessed_on", "text", None),
        ("production_id", "int", None),
    ),
    add_required=("assessed_on", "activity", "hazard"),
    extra=(
        plain_report_leaf(
            "high",
            "approved high-scoring risk assessments",
            consumables.high_risks,
            ("risk_assessment_id", "activity", "score", "assessed_on"),
        ),
    ),
)
