"""Scenes: the act/scene breakdown a rehearsal plan uses."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields

STATUSES = ("planned", "rehearsing", "staged", "cut")
TRANSITIONS = {
    "planned": ("rehearsing", "cut"),
    "rehearsing": ("staged", "planned", "cut"),
    "staged": ("rehearsing", "cut"),
    "cut": ("planned",),
}


@dataclass(frozen=True)
class Scene(TimestampedRecord):
    production_id: int
    act_number: int
    scene_number: int
    title: str
    location: str
    estimated_minutes: int | None
    status: str
    notes: str


_SCENES = Family("scenes", Scene, "scene")
_SPECS: dict[str, FieldSpec] = {
    "act_number": ("int", (1, 20, False)),
    "scene_number": ("int", (1, 99, False)),
    "title": ("optional_text", 160),
    "location": ("optional_text", 160),
    "estimated_minutes": ("int", (1, 240, False)),
    "notes": ("optional_text", 500),
}

get_scene = _SCENES.get
list_scenes = _SCENES.child_lister(
    get_production, "production_id", "act_number", status_choices=STATUSES
)
update_scene = _SCENES.updater(_SPECS)
set_scene_status = status_setter("scenes", "scene", get_scene, STATUSES, TRANSITIONS)


def create_scene(
    conn: Conn, production_id: int, *, actor: str, now: Stamp = None, **values: Any
) -> Scene:
    get_production(conn, production_id)
    cleaned = clean_fields(values, _SPECS, partial=False)
    if cleaned.get("act_number") is None:
        cleaned["act_number"] = 1
    if cleaned.get("scene_number") is None:
        cleaned["scene_number"] = 1
    row = {**cleaned, "production_id": production_id, "status": "planned"}
    return _SCENES.create(
        conn,
        row,
        actor,
        now,
        unique_field="scene_number",
        unique_scope={
            "production_id": production_id,
            "act_number": cleaned["act_number"],
        },
    )


def scene_breakdown(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Scenes in running order with a cumulative minute count."""
    get_production(conn, production_id)
    rows = query_dicts(
        conn,
        """
        SELECT id AS scene_id, act_number, scene_number, title,
               location, estimated_minutes, status
        FROM scenes
        WHERE production_id = ? AND status != 'cut'
        ORDER BY act_number, scene_number
        """,
        (production_id,),
    )
    running = 0
    for row in rows:
        running += int(row["estimated_minutes"] or 0)
        row["cumulative_minutes"] = running
    return rows
