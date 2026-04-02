"""First aid incidents: audience and company welfare.

Every incident is logged with severity and treatment;
ambulance calls and open cases are the duty manager's
handover at the end of the performance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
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


def close_first_aid(
    conn: Conn,
    incident_id: int,
    *,
    actor: str,
    referred: bool = False,
    now: Stamp = None,
) -> FirstAidIncident:
    """Close an incident, or mark it referred onward."""
    incident = get_first_aid_incident(conn, incident_id)
    if incident.status != "open":
        raise conflict("first_aid_closed", "incident is already closed")
    return _INCIDENTS.update(
        conn,
        incident_id,
        {"status": "referred" if referred else "closed"},
        actor,
        now,
    )


def first_aid_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Incidents by severity, ambulance calls, open cases."""
    rows = query_dicts(
        conn,
        """
        SELECT severity, ambulance_called, status, location
        FROM first_aid_incidents
        WHERE performance_id = ?
        """,
        (performance_id,),
    )
    by_severity = {
        severity: sum(1 for row in rows if row["severity"] == severity) for severity in SEVERITIES
    }
    return {
        "performance_id": performance_id,
        "incidents": len(rows),
        "by_severity": by_severity,
        "ambulance_calls": sum(int(row["ambulance_called"]) for row in rows),
        "open_cases": sum(1 for row in rows if row["status"] == "open"),
        "referred": sum(1 for row in rows if row["status"] == "referred"),
        "locations": sorted({str(row["location"]) for row in rows if str(row["location"]).strip()}),
    }
