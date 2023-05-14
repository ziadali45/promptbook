"""Action items: rehearsal notes that someone must close."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.validation import FieldSpec

CATEGORIES = ("general", "staging", "props", "costume", "technical", "music", "safety")
PRIORITIES = ("low", "normal", "high", "urgent")
STATUSES = ("open", "in_progress", "blocked", "done", "dropped")
TRANSITIONS = {
    "open": ("in_progress", "blocked", "done", "dropped"),
    "in_progress": ("blocked", "done", "dropped", "open"),
    "blocked": ("in_progress", "dropped", "open"),
    "done": ("open",),
    "dropped": ("open",),
}


@dataclass(frozen=True)
class ActionItem(TimestampedRecord):
    production_id: int
    rehearsal_id: int | None
    owner_id: int | None
    title: str
    category: str
    priority: str
    status: str
    due_on: str | None
    completed_on: str | None
    notes: str


_ITEMS = Family("action_items", ActionItem, "action_item")
_SPECS: dict[str, FieldSpec] = {
    "title": ("text", 200),
    "category": ("choice", CATEGORIES),
    "priority": ("choice", PRIORITIES),
    "notes": ("optional_text", 500),
}

get_item = _ITEMS.get
list_items = _ITEMS.child_lister(
    get_production, "production_id", "due_on", status_choices=STATUSES
)
update_item = _ITEMS.updater(_SPECS)
