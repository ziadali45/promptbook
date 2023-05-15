"""CLI leaves for scenes and action items."""

from __future__ import annotations

from promptbook import action_items, scenes
from promptbook.cli_core import (
    actor_call,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
    update_leaf,
)
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import id_report_leaf, status_leaf
from promptbook.cli_specs import ID, NOTES, ArgSpec, Leaf, args_with, id_choice_args, spec_values

_SCENE: tuple[ArgSpec, ...] = (
    ("act_number", "int", None),
    ("scene_number", "int", None),
    ("title", "text", None),
    ("location", "text", None),
    ("estimated_minutes", "int", None),
    NOTES,
)

SCENE_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add a scene to a production",
        record_handler(
            lambda a, c: actor_call(scenes.create_scene, c, a.id, **spec_values(a, _SCENE))
        ),
        args_with(_SCENE, ID, required=("id",)),
    ),
    (
        "list",
        "list production scenes",
        page_handler(
            lambda a, c, limit, offset: scenes.list_scenes(
                _conn(c), a.id, status=a.status, limit=limit, offset=offset
            ),
            ("id", "act_number", "scene_number", "title", "status"),
        ),
        id_choice_args("status", scenes.STATUSES),
    ),
    show_leaf("show", "scene", scenes.get_scene),
    update_leaf("update", "a scene", _SCENE, scenes.update_scene),
    status_leaf("scene", scenes.set_scene_status, scenes.STATUSES),
    id_report_leaf(
        "breakdown",
        "scene breakdown in running order",
        scenes.scene_breakdown,
        ("scene_id", "act_number", "scene_number", "title", "cumulative_minutes"),
    ),
)

_ITEM: tuple[ArgSpec, ...] = (
    ("title", "text", None),
    ("category", "choice", action_items.CATEGORIES),
    ("priority", "choice", action_items.PRIORITIES),
    NOTES,
)

ITEM_LEAVES: tuple[Leaf, ...] = (
    (
        "add",
        "add an action item",
        record_handler(
            lambda a, c: actor_call(
                action_items.create_item,
                c,
                a.id,
                rehearsal_id=a.rehearsal_id,
                owner_id=a.owner_id,
                due_on=a.due_on,
                **spec_values(a, _ITEM),
            )
        ),
        args_with(
            _ITEM,
            ID,
            ("rehearsal_id", "int", None),
            ("owner_id", "int", None),
            ("due_on", "text", None),
            required=("id", "title"),
        ),
    ),
    (
        "list",
        "list production action items",
        page_handler(
            lambda a, c, limit, offset: action_items.list_items(
                _conn(c), a.id, status=a.status, limit=limit, offset=offset
            ),
            ("id", "title", "category", "priority", "status", "due_on"),
        ),
        id_choice_args("status", action_items.STATUSES),
    ),
    show_leaf("show", "action item", action_items.get_item),
    update_leaf("update", "an action item", _ITEM, action_items.update_item),
)

ITEM_REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "status",
        "set action item status",
        record_handler(
            lambda a, c: actor_call(
                action_items.set_item_status,
                c,
                a.id,
                status=a.status,
                completed_on=a.completed_on,
            )
        ),
        args_with(
            (("status", "choice", action_items.STATUSES), ("completed_on", "text", None)),
            ID,
            required=("id", "status"),
        ),
    ),
    (
        "overdue",
        "overdue action items as of a date",
        lambda a, c: list_result(
            action_items.overdue_items(_conn(c), a.id, as_of=a.as_of),
            ("item_id", "title", "priority", "status", "due_on", "owner_name"),
        ),
        args_with((("as_of", "text", None),), ID, required=("id", "as_of")),
    ),
)
