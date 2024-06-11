"""CLI leaves for scenes and action items."""

from __future__ import annotations

from promptbook import action_items, scenes
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves
from promptbook.cli_report_leaves import id_report_leaf
from promptbook.cli_specs import ID, NOTES, ArgSpec, Leaf, args_with

_SCENE: tuple[ArgSpec, ...] = (
    ("act_number", "int", None),
    ("scene_number", "int", None),
    ("title", "text", None),
    ("location", "text", None),
    ("estimated_minutes", "int", None),
    NOTES,
)

SCENE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="scene",
    specs=_SCENE,
    creator=scenes.create_scene,
    lister=scenes.list_scenes,
    getter=scenes.get_scene,
    updater=scenes.update_scene,
    statuses=scenes.STATUSES,
    setter=scenes.set_scene_status,
    list_fields=("id", "act_number", "scene_number", "title", "status"),
    extra=(
        id_report_leaf(
            "breakdown",
            "scene breakdown in running order",
            scenes.scene_breakdown,
            ("scene_id", "act_number", "scene_number", "title", "cumulative_minutes"),
        ),
    ),
)

_ITEM: tuple[ArgSpec, ...] = (
    ("title", "text", None),
    ("category", "choice", action_items.CATEGORIES),
    ("priority", "choice", action_items.PRIORITIES),
    NOTES,
)

ITEM_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="action item",
    specs=_ITEM,
    creator=action_items.create_item,
    lister=action_items.list_items,
    getter=action_items.get_item,
    updater=action_items.update_item,
    statuses=action_items.STATUSES,
    setter=action_items.set_item_status,
    list_fields=("id", "title", "category", "priority", "status", "due_on"),
    add_specs=(
        ("rehearsal_id", "int", None),
        ("owner_id", "int", None),
        ("due_on", "text", None),
    ),
    add_required=("title",),
    status_specs=(("completed_on", "text", None),),
)

ITEM_REPORT_LEAVES: tuple[Leaf, ...] = (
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
