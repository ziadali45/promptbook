"""Volunteers and their shifts.

A volunteer applies, becomes active, and takes shifts.
Only an active volunteer can be scheduled, and a worked
shift must record its minutes so contributed time is
measured rather than guessed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

VOLUNTEER_STATUSES = ("applied", "active", "inactive")
VOLUNTEER_TRANSITIONS = {
    "applied": ("active", "inactive"),
    "active": ("inactive",),
    "inactive": ("active",),
}


@dataclass(frozen=True)
class Volunteer(TimestampedRecord):
    code: str
    name: str
    email: str
    skills: str
    joined_on: str | None
    status: str
    notes: str

    @property
    def schedulable(self) -> bool:
        return self.status == "active"


_VOLUNTEERS = Family("volunteers", Volunteer, "volunteer")
_VOLUNTEER_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 200),
    "email": ("optional_text", 200),
    "skills": ("optional_text", 300),
    "notes": ("optional_text", 500),
}
get_volunteer = _VOLUNTEERS.get
update_volunteer = _VOLUNTEERS.updater(_VOLUNTEER_SPECS, unique_field="code")
list_volunteers = _VOLUNTEERS.lister("code", {"status": VOLUNTEER_STATUSES}, active=False)

register_volunteer = _VOLUNTEERS.creator(
    _VOLUNTEER_SPECS,
    "code",
    "name",
    defaults={"status": "applied"},
    active=False,
    dates=("joined_on",),
    unique_field="code",
)


def _volunteer_guard(conn: Conn, volunteer: Volunteer, target: str, extra: dict[str, Any]) -> None:
    if target == "inactive":
        scheduled = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS scheduled_shifts FROM volunteer_shifts
            WHERE volunteer_id = ? AND status = 'scheduled'
            """,
            (volunteer.id,),
        )
        if int(scheduled[0]["scheduled_shifts"]):
            raise conflict("volunteer_shifts_scheduled", "settle scheduled shifts first")


set_volunteer_status = status_setter(
    "volunteers",
    "volunteer",
    get_volunteer,
    VOLUNTEER_STATUSES,
    VOLUNTEER_TRANSITIONS,
    guard=_volunteer_guard,
)


SHIFT_STATUSES = ("scheduled", "worked", "no_show", "cancelled")
SHIFT_TRANSITIONS = {
    "scheduled": ("worked", "no_show", "cancelled"),
    "worked": (),
    "no_show": ("scheduled",),
    "cancelled": ("scheduled",),
}


@dataclass(frozen=True)
class VolunteerShift(TimestampedRecord):
    volunteer_id: int
    production_id: int | None
    shift_on: str
    role: str
    minutes: int
    status: str
    notes: str

    @property
    def hours(self) -> float:
        return self.minutes / 60


_SHIFTS = Family("volunteer_shifts", VolunteerShift, "volunteer_shift")
_SHIFT_SPECS: dict[str, FieldSpec] = {
    "role": ("optional_text", 120),
    "minutes": ("int", (0, 1440, False)),
    "notes": ("optional_text", 500),
}
get_shift = _SHIFTS.get
update_shift = _SHIFTS.updater(_SHIFT_SPECS)
list_shifts = _SHIFTS.child_lister(get_volunteer, "volunteer_id", "shift_on", SHIFT_STATUSES)


def _shift_parent_guard(volunteer: Volunteer) -> None:
    if not volunteer.schedulable:
        raise conflict("volunteer_not_active", "only active volunteers take shifts")


schedule_shift = _SHIFTS.child_creator(
    get_volunteer,
    "volunteer_id",
    _SHIFT_SPECS,
    defaults={"minutes": 0, "status": "scheduled"},
    dates=("shift_on",),
    required_dates=("shift_on",),
    refs=(("production_id", get_production),),
    parent_guard=_shift_parent_guard,
)


def _shift_guard(conn: Conn, shift: VolunteerShift, target: str, extra: dict[str, Any]) -> None:
    if target == "worked" and not shift.minutes:
        raise conflict("volunteer_shift_minutes_required", "record worked minutes first")


set_shift_status = status_setter(
    "volunteer_shifts",
    "volunteer_shift",
    get_shift,
    SHIFT_STATUSES,
    SHIFT_TRANSITIONS,
    guard=_shift_guard,
)


def volunteers_by_status(conn: Conn) -> list[dict[str, Any]]:
    """Volunteer counts grouped by pipeline status."""
    return query_dicts(
        conn,
        """
        SELECT status, COUNT(*) AS volunteers,
               MIN(joined_on) AS earliest_joined_on
        FROM volunteers
        GROUP BY status
        ORDER BY volunteers DESC, status
        """,
    )


def shift_minutes_by_role(conn: Conn) -> list[dict[str, Any]]:
    """Worked volunteer minutes grouped by shift role."""
    return query_dicts(
        conn,
        """
        SELECT COALESCE(NULLIF(role, ''), 'general') AS role,
               COUNT(*) AS worked_shifts,
               COUNT(DISTINCT volunteer_id) AS volunteers,
               SUM(minutes) AS worked_minutes
        FROM volunteer_shifts
        WHERE status = 'worked'
        GROUP BY role
        ORDER BY worked_minutes DESC, role
        """,
    )
