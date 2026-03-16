"""Quick changes: costume swaps against the clock.

Each planned change names the actor, the costumes, the
scene, the seconds allowed, and the dresser waiting in
the wings; tight changes are rehearsed first.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production

STATUSES = ("planned", "rehearsed", "cut")


@dataclass(frozen=True)
class QuickChange(TimestampedRecord):
    production_id: int
    person_id: int
    from_costume: str
    to_costume: str
    scene_ref: str
    allowed_seconds: int
    dresser: str
    status: str
    notes: str


_CHANGES = Family("quick_changes", QuickChange, "quick_change")
get_quick_change = _CHANGES.get
list_quick_changes = _CHANGES.child_lister(
    get_production, "production_id", "allowed_seconds", status_choices=STATUSES
)
