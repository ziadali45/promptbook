"""CLI leaves for props, costumes, and fittings."""

from __future__ import annotations

from promptbook import costumes, props
from promptbook.cli_register import (
    child_leaves,
    plain_report_leaf,
    register_family_leaves,
)
from promptbook.cli_report_leaves import id_report_leaf
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf
from promptbook.inventory import ASSIGNMENT_STATUSES, CONDITIONS

_PROP: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("category", "choice", props.CATEGORIES),
    ("quantity", "int", None),
    ("condition", "choice", CONDITIONS),
    ("location", "text", None),
    ("owner", "text", None),
    ("replacement_cost_cents", "text", None),
    NOTES,
)

PROP_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="prop",
    specs=_PROP,
    creator=props.create_prop,
    lister=props.list_props,
    getter=props.get_prop,
    updater=props.update_prop,
    set_active=props.set_prop_active,
    list_fields=("id", "code", "name", "category", "quantity", "condition", "location"),
    add_required=("code", "name"),
    choice_field="condition",
    choice_values=CONDITIONS,
)

_ASSIGNMENT: tuple[ArgSpec, ...] = (
    ("scene", "text", None),
    ("quantity", "int", None),
    NOTES,
)

PROP_REPORT_LEAVES: tuple[Leaf, ...] = (
    *child_leaves(
        entity="prop assignment",
        specs=_ASSIGNMENT,
        creator=props.assign_prop,
        lister=props.list_assignments,
        getter=props.get_assignment,
        updater=props.update_assignment,
        statuses=ASSIGNMENT_STATUSES,
        setter=props.set_assignment_status,
        list_fields=("id", "prop_id", "scene", "quantity", "status", "needed_on"),
        add_specs=(("production_id", "int", None), ("needed_on", "text", None)),
        add_required=("production_id",),
        status_specs=(("returned_on", "text", None),),
        add_name="assign",
        list_name="assignments",
        show_name="assignment-show",
        update_name="assignment-update",
        status_name="assignment-status",
    ),
    id_report_leaf(
        "readiness",
        "prop readiness for a production",
        props.prop_readiness,
        (
            "assignment_id",
            "prop_code",
            "prop_name",
            "scene",
            "quantity",
            "status",
            "needed_on",
            "condition",
        ),
    ),
    plain_report_leaf(
        "summary",
        "prop summary by condition",
        props.condition_summary,
        ("condition", "props"),
    ),
)

_COSTUME: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("size", "text", None),
    ("period", "text", None),
    ("condition", "choice", CONDITIONS),
    ("cleaning_state", "choice", costumes.CLEANING_STATES),
    ("maker", "text", None),
    ("location", "text", None),
    ("cost_cents", "text", None),
    NOTES,
)

COSTUME_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="costume",
    specs=_COSTUME,
    creator=costumes.create_costume,
    lister=costumes.list_costumes,
    getter=costumes.get_costume,
    updater=costumes.update_costume,
    set_active=costumes.set_costume_active,
    list_fields=("id", "code", "name", "size", "condition", "cleaning_state"),
    add_required=("code", "name"),
    choice_field="condition",
    choice_values=CONDITIONS,
    extra=(
        plain_report_leaf(
            "cleaning-queue",
            "costumes awaiting cleaning",
            costumes.cleaning_queue,
            ("costume_id", "code", "name", "cleaning_state", "location"),
        ),
    ),
)

_FITTING: tuple[ArgSpec, ...] = (
    ("measurements", "text", None),
    ("alteration_notes", "text", None),
    NOTES,
)

FITTING_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="costume fitting",
    specs=_FITTING,
    creator=costumes.schedule_fitting,
    lister=costumes.list_fittings,
    getter=costumes.get_fitting,
    updater=costumes.update_fitting,
    statuses=costumes.FITTING_STATUSES,
    setter=costumes.set_fitting_status,
    list_fields=("id", "costume_id", "person_id", "fitting_on", "status", "due_on"),
    add_specs=(
        ("person_id", "int", None),
        ("production_id", "int", None),
        ("role_id", "int", None),
        ("fitting_on", "text", None),
        ("due_on", "text", None),
    ),
    add_required=("person_id", "production_id", "fitting_on"),
    add_name="schedule",
    extra=(
        id_report_leaf(
            "plot",
            "costume plot for a production",
            costumes.costume_plot,
            (
                "fitting_id",
                "costume_code",
                "costume_name",
                "person_name",
                "role_name",
                "fitting_on",
                "status",
            ),
        ),
    ),
)
