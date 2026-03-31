"""First aid incidents: audience and company welfare.

Every incident is logged with severity and treatment;
ambulance calls and open cases are the duty manager's
handover at the end of the performance.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_time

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


def report_first_aid(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    reported_at: str,
    location: str = "",
    severity: str = "minor",
    treated_by: str = "",
    ambulance_called: bool = False,
    now: Stamp = None,
) -> FirstAidIncident:
    """Log one first aid incident during a performance."""
    get_performance(conn, performance_id)
    if severity not in SEVERITIES:
        raise validation("first_aid_severity", "unknown severity")
    if severity == "serious" and not treated_by.strip():
        raise conflict("first_aid_treater", "serious incidents need a named treater")
    return _INCIDENTS.create(
        conn,
        {
            "performance_id": performance_id,
            "reported_at": parse_time("reported_at", reported_at),
            "location": location.strip(),
            "severity": severity,
            "treated_by": treated_by.strip() or actor,
            "ambulance_called": int(ambulance_called),
            "status": "open",
        },
        actor,
        now,
    )
