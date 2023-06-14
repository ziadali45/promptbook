"""Touring: tours, stops, travel, lodging, and settlement."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

STATUSES = ("planning", "booked", "on_tour", "completed", "cancelled")
TRANSITIONS = {
    "planning": ("booked", "cancelled"),
    "booked": ("on_tour", "cancelled"),
    "on_tour": ("completed", "cancelled"),
    "completed": (),
    "cancelled": ("planning",),
}


@dataclass(frozen=True)
class Tour(TimestampedRecord):
    production_id: int
    code: str
    name: str
    starts_on: str | None
    ends_on: str | None
    status: str
    notes: str
    active: int


_TOURS = Family("tours", Tour, "tour")
_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "notes": ("optional_text", 500),
}

get_tour = _TOURS.get
list_tours = _TOURS.child_lister(
    get_production, "production_id", "starts_on", status_choices=STATUSES
)
update_tour = _TOURS.updater(_SPECS, unique_field="code")
set_tour_active = _TOURS.active
set_tour_status = status_setter("tours", "tour", get_tour, STATUSES, TRANSITIONS)
create_tour = _TOURS.child_creator(
    get_production,
    "production_id",
    _SPECS,
    "code",
    "name",
    extra={"status": "planning", "active": 1},
    dates=("starts_on", "ends_on"),
    unique_field="code",
)


STOP_STATUSES = ("planned", "confirmed", "played", "cancelled")
STOP_TRANSITIONS = {
    "planned": ("confirmed", "cancelled"),
    "confirmed": ("played", "cancelled"),
    "played": (),
    "cancelled": ("planned",),
}


@dataclass(frozen=True)
class TourStop(TimestampedRecord):
    tour_id: int
    venue_id: int | None
    city: str
    arrives_on: str
    departs_on: str
    guarantee_cents: int | None
    split_bp: int
    box_office_cents: int | None
    status: str
    notes: str


_STOPS = Family("tour_stops", TourStop, "tour_stop")
_STOP_SPECS: dict[str, FieldSpec] = {
    "city": ("optional_text", 120),
    "guarantee_cents": ("money_cents", (0, 2_000_000_000, False)),
    "split_bp": ("int", (0, 10000, False)),
    "box_office_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}

get_stop = _STOPS.get
list_stops = _STOPS.child_lister(
    get_tour, "tour_id", "arrives_on", status_choices=STOP_STATUSES
)
update_stop = _STOPS.updater(_STOP_SPECS)
set_stop_status = status_setter(
    "tour_stops", "tour_stop", get_stop, STOP_STATUSES, STOP_TRANSITIONS
)
