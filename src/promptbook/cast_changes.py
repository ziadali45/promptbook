"""Cast changes: understudies and covers going on.

When the announced principal cannot play, the change
is recorded against the performance, role, and person
who actually went on — the archive and the payroll
both need the true cast, not the printed one.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

STATUSES = ("announced", "played", "withdrawn")


@dataclass(frozen=True)
class CastChange(TimestampedRecord):
    performance_id: int
    role_id: int
    person_id: int
    reason: str
    announced_on: str
    status: str
    notes: str


_CHANGES = Family("cast_changes", CastChange, "cast_change")
get_cast_change = _CHANGES.get
list_cast_changes = _CHANGES.child_lister(
    get_performance, "performance_id", "announced_on", status_choices=STATUSES
)
