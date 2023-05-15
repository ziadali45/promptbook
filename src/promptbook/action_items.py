"""Action items: rehearsal notes that someone must close."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.rehearsals import get_rehearsal
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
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


def _completion_guard(
    _conn: Conn, _item: ActionItem, status: str, extra: dict[str, Any]
) -> None:
    completed = extra.pop("completed_on", None)
    if status == "done":
        if not completed:
            raise conflict("completed_on_required", "done items need a completion date")
        extra["completed_on"] = parse_date("completed_on", completed).isoformat()
    elif status == "open":
        extra["completed_on"] = None


set_item_status = status_setter(
    "action_items", "action_item", get_item, STATUSES, TRANSITIONS,
    guard=_completion_guard,
)


def overdue_items(conn: Conn, production_id: int, *, as_of: str) -> list[dict[str, Any]]:
    """Open items past their due date, most urgent first."""
    get_production(conn, production_id)
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT i.id AS item_id, i.title, i.category, i.priority,
               i.status, i.due_on, p.name AS owner_name
        FROM action_items i
        LEFT JOIN people p ON p.id = i.owner_id
        WHERE i.production_id = ? AND i.due_on IS NOT NULL
          AND i.due_on < ? AND i.status NOT IN ('done', 'dropped')
        ORDER BY CASE i.priority WHEN 'urgent' THEN 0 WHEN 'high' THEN 1
                 WHEN 'normal' THEN 2 ELSE 3 END, i.due_on
        """,
        (production_id, day),
    )
