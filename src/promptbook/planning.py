"""Production planning: milestones and readiness checks."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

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
