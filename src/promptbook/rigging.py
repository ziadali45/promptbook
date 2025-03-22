"""Rigging systems and their load inspections.

A flying or lifting system stays in service only while
its inspection is current. Completing an inspection
moves the system inspection dates with the result, and a
failed result takes the system out of service at once.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec
from promptbook.venues import get_venue

SYSTEM_STATUSES = ("in_service", "out_of_service", "decommissioned")
SYSTEM_TRANSITIONS = {
    "in_service": ("out_of_service", "decommissioned"),
    "out_of_service": ("in_service", "decommissioned"),
    "decommissioned": (),
}


@dataclass(frozen=True)
class RiggingSystem(TimestampedRecord):
    code: str
    name: str
    venue_id: int | None
    production_id: int | None
    load_capacity_kg: int
    installed_on: str | None
    last_inspection_on: str | None
    next_inspection_on: str | None
    status: str
    notes: str

    @property
    def inspection_due(self) -> bool:
        return self.next_inspection_on is None


_SYSTEMS = Family("rigging_systems", RiggingSystem, "rigging_system")
_SYSTEM_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 200),
    "load_capacity_kg": ("int", (0, 100000, False)),
    "notes": ("optional_text", 500),
}
get_system = _SYSTEMS.get
update_system = _SYSTEMS.updater(_SYSTEM_SPECS, unique_field="code")
list_systems = _SYSTEMS.lister("code", {"status": SYSTEM_STATUSES}, active=False)

install_system = _SYSTEMS.creator(
    _SYSTEM_SPECS,
    "code",
    "name",
    defaults={"load_capacity_kg": 0, "status": "in_service"},
    active=False,
    dates=("installed_on", "last_inspection_on", "next_inspection_on"),
    refs=(("venue_id", get_venue), ("production_id", get_production)),
    unique_field="code",
)


def _system_guard(conn: Conn, system: RiggingSystem, target: str, extra: dict[str, Any]) -> None:
    if target == "in_service" and system.next_inspection_on is None:
        raise conflict("rigging_inspection_missing", "inspect before returning to service")
    if target == "decommissioned":
        scheduled = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS scheduled_inspections
            FROM rigging_inspections
            WHERE system_id = ? AND status = 'scheduled'
            """,
            (system.id,),
        )
        if int(scheduled[0]["scheduled_inspections"]):
            raise conflict("rigging_inspections_scheduled", "settle inspections first")


set_system_status = status_setter(
    "rigging_systems",
    "rigging_system",
    get_system,
    SYSTEM_STATUSES,
    SYSTEM_TRANSITIONS,
    guard=_system_guard,
)


INSPECTION_RESULTS = ("pending", "passed", "failed")
INSPECTION_STATUSES = ("scheduled", "completed", "cancelled")
INSPECTION_TRANSITIONS = {
    "scheduled": ("completed", "cancelled"),
    "completed": (),
    "cancelled": ("scheduled",),
}


@dataclass(frozen=True)
class RiggingInspection(TimestampedRecord):
    system_id: int
    inspected_on: str
    inspector: str
    load_tested_kg: int
    result: str
    next_due_on: str | None
    status: str
    notes: str

    @property
    def passed(self) -> bool:
        return self.status == "completed" and self.result == "passed"


_INSPECTIONS = Family("rigging_inspections", RiggingInspection, "rigging_inspection")
_INSPECTION_SPECS: dict[str, FieldSpec] = {
    "inspector": ("text", 160),
    "load_tested_kg": ("int", (0, 100000, False)),
    "result": ("choice", INSPECTION_RESULTS),
    "notes": ("optional_text", 500),
}
get_inspection = _INSPECTIONS.get
update_inspection = _INSPECTIONS.updater(_INSPECTION_SPECS)
list_inspections = _INSPECTIONS.child_lister(
    get_system, "system_id", "inspected_on", INSPECTION_STATUSES
)


def _inspection_parent_guard(system: RiggingSystem) -> None:
    if system.status == "decommissioned":
        raise conflict("rigging_decommissioned", "decommissioned systems take no inspections")


schedule_inspection = _INSPECTIONS.child_creator(
    get_system,
    "system_id",
    _INSPECTION_SPECS,
    "inspector",
    defaults={"load_tested_kg": 0, "result": "pending", "status": "scheduled"},
    dates=("inspected_on", "next_due_on"),
    required_dates=("inspected_on",),
    parent_guard=_inspection_parent_guard,
)


def _inspection_guard(
    conn: Conn, inspection: RiggingInspection, target: str, extra: dict[str, Any]
) -> None:
    if target == "completed":
        raise conflict(
            "inspection_complete_via_complete", "complete through complete so dates move"
        )


set_inspection_status = status_setter(
    "rigging_inspections",
    "rigging_inspection",
    get_inspection,
    INSPECTION_STATUSES,
    INSPECTION_TRANSITIONS,
    guard=_inspection_guard,
)


def complete_inspection(
    conn: Conn, inspection_id: int, *, actor: str, now: Stamp = None
) -> RiggingInspection:
    """Complete an inspection, moving the system dates with it."""
    with mutation(conn, actor, now) as (_actor, stamp):
        inspection = get_inspection(conn, inspection_id)
        if inspection.status != "scheduled":
            raise conflict("inspection_not_scheduled", "only a scheduled inspection completes")
        if inspection.result == "pending":
            raise conflict("inspection_result_required", "record pass or fail first")
        system = get_system(conn, inspection.system_id)
        if inspection.load_tested_kg > system.load_capacity_kg:
            raise conflict("rigging_overload_test", "load test exceeds rated capacity")
        update_row(
            conn,
            "rigging_inspections",
            inspection_id,
            {"status": "completed", "updated_at": stamp},
        )
        update_row(
            conn,
            "rigging_systems",
            system.id,
            {
                "last_inspection_on": inspection.inspected_on,
                "next_inspection_on": inspection.next_due_on,
                "status": "in_service" if inspection.result == "passed" else "out_of_service",
                "updated_at": stamp,
            },
        )
        audit_event(
            conn,
            _actor,
            stamp,
            "rigging_inspection.completed",
            "rigging_inspection",
            inspection_id,
            inspection.result,
        )
    return get_inspection(conn, inspection_id)


def systems_by_status(conn: Conn) -> list[dict[str, Any]]:
    """Rigging systems and rated capacity grouped by status."""
    return query_dicts(
        conn,
        """
        SELECT status, COUNT(*) AS systems,
               SUM(load_capacity_kg) AS capacity_kg,
               SUM(next_inspection_on IS NULL) AS unscheduled,
               MIN(next_inspection_on) AS earliest_due_on
        FROM rigging_systems
        GROUP BY status
        ORDER BY systems DESC, status
        """,
    )


def inspections_by_result(conn: Conn) -> list[dict[str, Any]]:
    """Completed rigging inspections grouped by result."""
    return query_dicts(
        conn,
        """
        SELECT result, COUNT(*) AS inspections,
               COUNT(DISTINCT system_id) AS systems,
               MAX(load_tested_kg) AS heaviest_test_kg,
               MAX(inspected_on) AS latest_inspection_on
        FROM rigging_inspections
        WHERE status = 'completed'
        GROUP BY result
        ORDER BY inspections DESC, result
        """,
    )
