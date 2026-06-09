"""Performance crew calls: departments called, crew arrived.

Each department is called once per performance; arrivals
cannot exceed the headcount called, and the summary shows
which departments are still short before curtain.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_time

DEPARTMENTS = ("stage", "lighting", "sound", "wardrobe", "props", "fly")
CREW_STATUSES = ("called", "complete", "short")


@dataclass(frozen=True)
class CrewCall(TimestampedRecord):
    performance_id: int
    department: str
    call_at: str
    headcount: int
    arrived_count: int
    status: str
    notes: str


_CALLS = Family("performance_crew_calls", CrewCall, "crew_call")
get_crew_call = _CALLS.get
list_crew_calls = _CALLS.child_lister(
    get_performance, "performance_id", "call_at", status_choices=CREW_STATUSES
)


def call_crew(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    department: str,
    call_at: str,
    headcount: int,
    now: Stamp = None,
) -> CrewCall:
    """Call one department for a performance."""
    performance = get_performance(conn, performance_id)
    if department not in DEPARTMENTS:
        raise validation("crew_department", "unknown department")
    if headcount < 1:
        raise validation("crew_headcount", "headcount must be positive")
    existing = query_dicts(
        conn,
        "SELECT id FROM performance_crew_calls WHERE performance_id = ?"
        " AND department = ?",
        (performance.id, department),
    )
    if existing:
        raise conflict("crew_called", "department already called")
    return _CALLS.create(
        conn,
        {
            "performance_id": performance.id,
            "department": department,
            "call_at": parse_time("call_at", call_at),
            "headcount": headcount,
            "status": "called",
        },
        actor,
        now,
    )


def record_crew_arrivals(
    conn: Conn,
    call_id: int,
    *,
    actor: str,
    arrived_count: int,
    now: Stamp = None,
) -> CrewCall:
    """Record how many of the called crew arrived."""
    crew_call = get_crew_call(conn, call_id)
    if crew_call.status != "called":
        raise conflict("crew_counted", "arrivals already recorded")
    if arrived_count < 0 or arrived_count > crew_call.headcount:
        raise conflict("crew_arrivals", "arrivals exceed the headcount")
    return _CALLS.update(
        conn,
        call_id,
        {
            "arrived_count": arrived_count,
            "status": "complete" if arrived_count == crew_call.headcount else "short",
        },
        actor,
        now,
    )


def crew_call_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Crew completeness for one performance."""
    crew_rows = query_dicts(
        conn,
        "SELECT department, headcount, arrived_count, status"
        " FROM performance_crew_calls WHERE performance_id = ?",
        (performance_id,),
    )
    called_total = sum(int(row["headcount"]) for row in crew_rows)
    arrived_total = sum(int(row["arrived_count"]) for row in crew_rows)
    return {
        "performance_id": performance_id,
        "departments": len(crew_rows),
        "called": called_total,
        "arrived": arrived_total,
        "short_departments": sorted(
            str(row["department"]) for row in crew_rows if row["status"] == "short"
        ),
        "arrived_bp": share_bp(arrived_total, called_total),
    }
