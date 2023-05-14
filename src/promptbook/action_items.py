"""Action items: rehearsal notes that someone must close."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.rehearsals import get_rehearsal
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date
from promptbook.validation import FieldSpec, clean_fields, require_present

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


def create_item(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    rehearsal_id: int | None = None,
    owner_id: int | None = None,
    due_on: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> ActionItem:
    get_production(conn, production_id)
    if rehearsal_id is not None:
        rehearsal = get_rehearsal(conn, rehearsal_id)
        if rehearsal.production_id != production_id:
            raise conflict(
                "rehearsal_wrong_production", "rehearsal belongs to another production"
            )
    if owner_id is not None:
        get_person(conn, owner_id)
    cleaned = clean_fields(values, _SPECS, partial=False)
    require_present(cleaned, "action_item", "title")
    cleaned["category"] = cleaned.get("category") or "general"
    cleaned["priority"] = cleaned.get("priority") or "normal"
    row = {
        **cleaned,
        "production_id": production_id,
        "rehearsal_id": rehearsal_id,
        "owner_id": owner_id,
        "status": "open",
        "due_on": parse_date("due_on", due_on).isoformat() if due_on else None,
        "completed_on": None,
    }
    return _ITEMS.create(conn, row, actor, now)
