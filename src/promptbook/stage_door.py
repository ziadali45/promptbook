"""Stage door sign-ins: who is in the building.

Company members sign in per performance; anyone still
marked in the building after the half is the chase list.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

STATUSES = ("in_building", "signed_out")


@dataclass(frozen=True)
class StageDoorSignin(TimestampedRecord):
    performance_id: int
    person_id: int
    signed_in_at: str
    signed_out_at: str | None
    status: str
    notes: str


_SIGNINS = Family("stage_door_signins", StageDoorSignin, "stage_door_signin")
get_stage_door_signin = _SIGNINS.get
list_stage_door_signins = _SIGNINS.child_lister(
    get_performance, "performance_id", "signed_in_at", status_choices=STATUSES
)
