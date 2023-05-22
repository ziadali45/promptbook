"""Production planning: milestones and readiness checks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

MILESTONE_STATUSES = ("pending", "reached", "missed", "dropped")
MILESTONE_TRANSITIONS = {
    "pending": ("reached", "missed", "dropped"),
    "reached": (),
    "missed": ("reached", "dropped"),
    "dropped": ("pending",),
}
READINESS_AREAS = (
    "casting", "rehearsal", "set", "costume", "props",
    "technical", "marketing", "box_office", "safety",
)
READINESS_STATUSES = ("pending", "ready", "blocked", "waived")
READINESS_TRANSITIONS = {
    "pending": ("ready", "blocked", "waived"),
    "blocked": ("ready", "pending", "waived"),
    "ready": ("pending", "blocked"),
    "waived": ("pending",),
}


@dataclass(frozen=True)
class Milestone(TimestampedRecord):
    production_id: int
    name: str
    due_on: str
    status: str
    completed_on: str | None
    owner_id: int | None
    notes: str


_MILESTONES = Family("milestones", Milestone, "milestone")
_MILESTONE_SPECS: dict[str, FieldSpec] = {
    "name": ("text", 160),
    "notes": ("optional_text", 500),
}

get_milestone = _MILESTONES.get

list_milestones = _MILESTONES.child_lister(
    get_production, "production_id", "due_on", status_choices=MILESTONE_STATUSES
)
update_milestone = _MILESTONES.updater(_MILESTONE_SPECS)


def create_milestone(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    due_on: str,
    owner_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Milestone:
    get_production(conn, production_id)
    if owner_id is not None:
        get_person(conn, owner_id)
    cleaned = clean_fields(values, _MILESTONE_SPECS, partial=False)
    require_present(cleaned, "milestone", "name")
    row = {
        **cleaned,
        "production_id": production_id,
        "due_on": parse_date("due_on", due_on).isoformat(),
        "status": "pending",
        "completed_on": None,
        "owner_id": owner_id,
    }
    return _MILESTONES.create(conn, row, actor, now)


def _reached_guard(
    _conn: Conn, _milestone: Milestone, status: str, extra: dict[str, Any]
) -> None:
    completed = extra.pop("completed_on", None)
    if status == "reached":
        if not completed:
            raise conflict("completed_on_required", "reached milestones need a date")
        extra["completed_on"] = parse_date("completed_on", completed).isoformat()


set_milestone_status = status_setter(
    "milestones", "milestone", get_milestone,
    MILESTONE_STATUSES, MILESTONE_TRANSITIONS, guard=_reached_guard,
)


@dataclass(frozen=True)
class ReadinessItem(TimestampedRecord):
    production_id: int
    area: str
    item: str
    status: str
    checked_by: str
    checked_on: str | None
    notes: str


_READINESS = Family("readiness_items", ReadinessItem, "readiness_item")
_READINESS_SPECS: dict[str, FieldSpec] = {
    "area": ("choice", READINESS_AREAS),
    "item": ("text", 200),
    "notes": ("optional_text", 500),
}

get_readiness = _READINESS.get
list_readiness = _READINESS.child_lister(
    get_production, "production_id", "area", status_choices=READINESS_STATUSES
)
update_readiness = _READINESS.updater(_READINESS_SPECS)


def create_readiness(
    conn: Conn, production_id: int, *, actor: str, now: Stamp = None, **values: Any
) -> ReadinessItem:
    get_production(conn, production_id)
    cleaned = clean_fields(values, _READINESS_SPECS, partial=False)
    require_present(cleaned, "readiness_item", "area", "item")
    row = {
        **cleaned,
        "production_id": production_id,
        "status": "pending",
        "checked_by": "",
        "checked_on": None,
    }
    return _READINESS.create(conn, row, actor, now)
