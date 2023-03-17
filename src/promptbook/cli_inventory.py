"""CLI leaves for props, costumes, and fittings."""

from __future__ import annotations

from promptbook import costumes, props
from promptbook.cli_core import (
    active_leaf,
    actor_call,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
    update_leaf,
)
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_specs import (
    ACTIVE,
    CODE,
    ID,
    NAME,
    NOTES,
    ArgSpec,
    Leaf,
    args_with,
    flag_value,
    id_paging,
    list_args,
    spec_values,
)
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

PROP_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a prop",
        record_handler(
            lambda a, c: actor_call(props.create_prop, c, **spec_values(a, _PROP))
        ),
        args_with(_PROP, required=("code", "name")),
    ),
    (
        "list",
        "list props",
        page_handler(
            lambda a, c, limit, offset: props.list_props(
                _conn(c),
                active=flag_value(a.active),
                condition=a.condition,
                limit=limit,
                offset=offset,
            ),
            ("id", "code", "name", "category", "quantity", "condition", "location"),
        ),
        lambda parser: (
            list_args((ACTIVE,))(parser),
            parser.add_argument("--condition", choices=CONDITIONS),
        ),
    ),
    show_leaf("show", "prop", props.get_prop),
    update_leaf("update", "a prop", _PROP, props.update_prop),
    active_leaf("set-active", "a prop", props.set_prop_active),
    (
        "assign",
        "assign a prop to a production",
        record_handler(
            lambda a, c: actor_call(
                props.assign_prop,
                c,
                a.id,
                a.production_id,
                scene=a.scene,
                quantity=a.quantity,
                needed_on=a.needed_on,
                notes=a.notes,
            )
        ),
        args_with(
            (
                ("production_id", "int", None),
                ("scene", "text", None),
                ("quantity", "int", None),
                ("needed_on", "text", None),
                NOTES,
            ),
            ID,
            required=("id", "production_id"),
        ),
    ),
)

PROP_REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "assignments",
        "prop assignments for a production",
        page_handler(
            lambda a, c, limit, offset: props.list_assignments(
                _conn(c), a.id, status=a.status, limit=limit, offset=offset
            ),
            ("id", "prop_id", "scene", "quantity", "status", "needed_on"),
        ),
        lambda parser: (
            id_paging(parser),
            parser.add_argument("--status", choices=ASSIGNMENT_STATUSES),
        ),
    ),
    (
        "assignment-status",
        "set prop assignment status",
        record_handler(
            lambda a, c: actor_call(
                props.set_assignment_status,
                c,
                a.id,
                status=a.status,
                returned_on=a.returned_on,
            )
        ),
        args_with(
            (
                ("status", "choice", ASSIGNMENT_STATUSES),
                ("returned_on", "text", None),
            ),
            ID,
            required=("id", "status"),
        ),
    ),
    (
        "readiness",
        "prop readiness for a production",
        lambda a, c: list_result(
            props.prop_readiness(_conn(c), a.id),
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
        args_with((ID,), required=("id",)),
    ),
    (
        "summary",
        "prop summary by condition",
        lambda a, c: list_result(
            props.condition_summary(_conn(c)), ("condition", "props")
        ),
        args_with(()),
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

COSTUME_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a costume",
        record_handler(
            lambda a, c: actor_call(
                costumes.create_costume, c, **spec_values(a, _COSTUME)
            )
        ),
        args_with(_COSTUME, required=("code", "name")),
    ),
    (
        "list",
        "list costumes",
        page_handler(
            lambda a, c, limit, offset: costumes.list_costumes(
                _conn(c),
                active=flag_value(a.active),
                condition=a.condition,
                limit=limit,
                offset=offset,
            ),
            ("id", "code", "name", "size", "condition", "cleaning_state"),
        ),
        lambda parser: (
            list_args((ACTIVE,))(parser),
            parser.add_argument("--condition", choices=CONDITIONS),
        ),
    ),
    show_leaf("show", "costume", costumes.get_costume),
    update_leaf("update", "a costume", _COSTUME, costumes.update_costume),
    active_leaf("set-active", "a costume", costumes.set_costume_active),
    (
        "cleaning-queue",
        "costumes awaiting cleaning",
        lambda a, c: list_result(
            costumes.cleaning_queue(_conn(c)),
            ("costume_id", "code", "name", "cleaning_state", "location"),
        ),
        args_with(()),
    ),
)

FITTING_LEAVES: tuple[Leaf, ...] = (
    (
        "schedule",
        "schedule a costume fitting",
        record_handler(
            lambda a, c: actor_call(
                costumes.schedule_fitting,
                c,
                a.id,
                a.person_id,
                a.production_id,
                fitting_on=a.fitting_on,
                role_id=a.role_id,
                due_on=a.due_on,
                measurements=a.measurements,
                alteration_notes=a.alteration_notes,
                notes=a.notes,
            )
        ),
        args_with(
            (
                ("person_id", "int", None),
                ("production_id", "int", None),
                ("role_id", "int", None),
                ("fitting_on", "text", None),
                ("due_on", "text", None),
                ("measurements", "text", None),
                ("alteration_notes", "text", None),
                NOTES,
            ),
            ID,
            required=("id", "person_id", "production_id", "fitting_on"),
        ),
    ),
    (
        "list",
        "list fittings for a production",
        page_handler(
            lambda a, c, limit, offset: costumes.list_fittings(
                _conn(c), a.id, status=a.status, limit=limit, offset=offset
            ),
            ("id", "costume_id", "person_id", "fitting_on", "status", "due_on"),
        ),
        lambda parser: (
            id_paging(parser),
            parser.add_argument("--status", choices=costumes.FITTING_STATUSES),
        ),
    ),
    (
        "status",
        "set fitting status",
        record_handler(
            lambda a, c: actor_call(
                costumes.set_fitting_status, c, a.id, status=a.status
            )
        ),
        args_with(
            (("status", "choice", costumes.FITTING_STATUSES),),
            ID,
            required=("id", "status"),
        ),
    ),
    (
        "plot",
        "costume plot for a production",
        lambda a, c: list_result(
            costumes.costume_plot(_conn(c), a.id),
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
        args_with((ID,), required=("id",)),
    ),
)
