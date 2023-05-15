"""CLI leaves for scenes and action items."""

from __future__ import annotations

from promptbook import scenes
from promptbook.cli_core import actor_call, page_handler, record_handler, show_leaf, update_leaf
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
