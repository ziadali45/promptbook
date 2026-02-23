"""Design approvals: sign-off per design area.

Set, costume, lighting, sound, and projection each
need an explicit approval with its budget before build
starts; missing areas are the production meeting list.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production

AREAS = ("set", "costume", "lighting", "sound", "projection", "props")
STATUSES = ("approved", "revised", "withdrawn")


@dataclass(frozen=True)
class DesignApproval(TimestampedRecord):
    production_id: int
    area: str
    approved_by: str
    approved_on: str
    budget_cents: int
    status: str
    notes: str


_APPROVALS = Family("design_approvals", DesignApproval, "design_approval")
get_design_approval = _APPROVALS.get
list_design_approvals = _APPROVALS.child_lister(
    get_production, "production_id", "area", status_choices=STATUSES
)
