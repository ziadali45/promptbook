"""Follow spot assignments: operators per performance.

Each spot position has one operator while assigned, and
the target role is who they pick up on the cue sheet.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

STATUSES = ("assigned", "relieved", "cancelled")


@dataclass(frozen=True)
class FollowSpotAssignment(TimestampedRecord):
    performance_id: int
    operator_name: str
    position: str
    target_role: str
    status: str
    notes: str


_ASSIGNMENTS = Family("follow_spot_assignments", FollowSpotAssignment, "follow_spot_assignment")
get_follow_spot_assignment = _ASSIGNMENTS.get
list_follow_spot_assignments = _ASSIGNMENTS.child_lister(
    get_performance, "performance_id", "position", status_choices=STATUSES
)
