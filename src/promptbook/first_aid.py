"""First aid incidents: audience and company welfare.

Every incident is logged with severity and treatment;
ambulance calls and open cases are the duty manager's
handover at the end of the performance.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

SEVERITIES = ("minor", "moderate", "serious")
STATUSES = ("open", "closed", "referred")


@dataclass(frozen=True)
class FirstAidIncident(TimestampedRecord):
    performance_id: int
    reported_at: str
    location: str
    severity: str
    treated_by: str
    ambulance_called: int
    status: str
    notes: str


_INCIDENTS = Family("first_aid_incidents", FirstAidIncident, "first_aid_incident")
get_first_aid_incident = _INCIDENTS.get
list_first_aid_incidents = _INCIDENTS.child_lister(
    get_performance, "performance_id", "reported_at", status_choices=STATUSES
)
