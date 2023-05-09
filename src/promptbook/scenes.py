"""Scenes: the act/scene breakdown a rehearsal plan uses."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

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
