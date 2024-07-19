"""Education workshops and enrolments.

Enrolments draw places against workshop capacity in the
same transaction that records them. A full or cancelled
workshop refuses new enrolments rather than overbooking.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

WORKSHOP_STATUSES = ("scheduled", "open", "full", "completed", "cancelled")
WORKSHOP_TRANSITIONS = {
    "scheduled": ("open", "cancelled"),
    "open": ("full", "completed", "cancelled"),
    "full": ("open", "completed", "cancelled"),
    "completed": (),
    "cancelled": ("scheduled",),
}
_FEE_MONEY = ("money_cents", (0, 10_000_000, False))


@dataclass(frozen=True)
class Workshop(TimestampedRecord):
    code: str
    title: str
    facilitator: str
    production_id: int | None
    session_on: str
    starts_at: str
    ends_at: str
    capacity: int
    fee_cents: int
    status: str
    notes: str


_WORKSHOPS = Family("workshops", Workshop, "workshop")
_WORKSHOP_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "title": ("text", 200),
    "facilitator": ("optional_text", 160),
    "capacity": ("int", (1, 1000, False)),
    "fee_cents": _FEE_MONEY,
    "notes": ("optional_text", 500),
}
get_workshop = _WORKSHOPS.get
update_workshop = _WORKSHOPS.updater(_WORKSHOP_SPECS, unique_field="code")
list_workshops = _WORKSHOPS.lister("session_on", {"status": WORKSHOP_STATUSES}, active=False)


def create_workshop(
    conn: Conn,
    *,
    actor: str,
    session_on: str,
    starts_at: str,
    ends_at: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Workshop:
    """Schedule a workshop; the session window runs forwards."""
    if production_id is not None:
        get_production(conn, production_id)
    cleaned = clean_fields(values, _WORKSHOP_SPECS, partial=False)
    require_present(cleaned, "workshop", "code", "title")
    start = parse_time("starts_at", starts_at)
    finish = parse_time("ends_at", ends_at)
    if finish <= start:
        raise conflict("workshop_window_invalid", "workshop must end after it starts")
    row = {
        **cleaned,
        "production_id": production_id,
        "session_on": parse_date("session_on", session_on).isoformat(),
        "starts_at": start,
        "ends_at": finish,
        "capacity": cleaned.get("capacity") or 20,
        "fee_cents": cleaned.get("fee_cents") or 0,
        "status": "scheduled",
    }
    return _WORKSHOPS.create(conn, row, actor, now, unique_field="code")


set_workshop_status = status_setter(
    "workshops", "workshop", get_workshop, WORKSHOP_STATUSES, WORKSHOP_TRANSITIONS
)


ENROLMENT_STATUSES = ("booked", "attended", "no_show", "cancelled")
ENROLMENT_TRANSITIONS = {
    "booked": ("attended", "no_show", "cancelled"),
    "attended": (),
    "no_show": ("booked",),
    "cancelled": ("booked",),
}


@dataclass(frozen=True)
class WorkshopEnrolment(TimestampedRecord):
    workshop_id: int
    name: str
    email: str
    places: int
    paid_cents: int
    status: str
    notes: str


_ENROLMENTS = Family("workshop_enrolments", WorkshopEnrolment, "workshop_enrolment")
_ENROLMENT_SPECS: dict[str, FieldSpec] = {
    "name": ("text", 160),
    "email": ("optional_text", 200),
    "places": ("int", (1, 100, False)),
    "paid_cents": _FEE_MONEY,
    "notes": ("optional_text", 500),
}
get_enrolment = _ENROLMENTS.get
update_enrolment = _ENROLMENTS.updater(_ENROLMENT_SPECS)
list_enrolments = _ENROLMENTS.child_lister(get_workshop, "workshop_id", "id", ENROLMENT_STATUSES)


def enrol(
    conn: Conn,
    workshop_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> WorkshopEnrolment:
    """Enrol places against capacity; overbooking is refused."""
    cleaned = clean_fields(values, _ENROLMENT_SPECS, partial=False)
    require_present(cleaned, "workshop_enrolment", "name")
    places = int(cleaned.get("places") or 1)
    with mutation(conn, actor, now):
        workshop = get_workshop(conn, workshop_id)
        if workshop.status in ("completed", "cancelled"):
            raise conflict("workshop_closed", "workshop is not taking enrolments")
        taken = query_dicts(
            conn,
            "SELECT COALESCE(SUM(places), 0) AS taken FROM workshop_enrolments"
            " WHERE workshop_id = ? AND status = 'booked'",
            (workshop_id,),
        )[0]
        if int(taken["taken"]) + places > workshop.capacity:
            raise conflict("workshop_full", "enrolment exceeds workshop capacity")
        row = {
            **cleaned,
            "workshop_id": workshop_id,
            "places": places,
            "paid_cents": cleaned.get("paid_cents") or 0,
            "status": "booked",
        }
        return _ENROLMENTS.create(conn, row, actor, now)


set_enrolment_status = status_setter(
    "workshop_enrolments",
    "workshop_enrolment",
    get_enrolment,
    ENROLMENT_STATUSES,
    ENROLMENT_TRANSITIONS,
)


def workshop_summary(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Places, attendance, and fee income per workshop."""
    start = parse_date("since", since).isoformat()
    finish = parse_date("until", until).isoformat()
    if finish < start:
        raise conflict("window_inverted", "until must be on or after since")
    return query_dicts(
        conn,
        """
        SELECT w.id AS workshop_id, w.code, w.title, w.session_on,
               w.capacity, w.status,
               COALESCE(SUM(CASE WHEN e.status = 'booked'
                            THEN e.places ELSE 0 END), 0) AS booked_places,
               COALESCE(SUM(CASE WHEN e.status = 'attended'
                            THEN e.places ELSE 0 END), 0) AS attended_places,
               COALESCE(SUM(e.paid_cents), 0) AS paid_cents
        FROM workshops w
        LEFT JOIN workshop_enrolments e ON e.workshop_id = w.id
        WHERE w.session_on BETWEEN ? AND ?
        GROUP BY w.id, w.code, w.title, w.session_on, w.capacity, w.status
        ORDER BY w.session_on, w.code
        """,
        (start, finish),
    )


def facilitator_load(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Sessions and booked places per facilitator."""
    start = parse_date("since", since).isoformat()
    finish = parse_date("until", until).isoformat()
    if finish < start:
        raise conflict("window_inverted", "until must be on or after since")
    return query_dicts(
        conn,
        """
        SELECT w.facilitator, COUNT(DISTINCT w.id) AS sessions,
               COALESCE(SUM(e.places), 0) AS booked_places,
               COALESCE(SUM(e.paid_cents), 0) AS paid_cents
        FROM workshops w
        LEFT JOIN workshop_enrolments e
          ON e.workshop_id = w.id AND e.status = 'booked'
        WHERE w.session_on BETWEEN ? AND ? AND w.facilitator != ''
        GROUP BY w.facilitator ORDER BY sessions DESC, w.facilitator
        """,
        (start, finish),
    )
