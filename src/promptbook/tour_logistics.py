"""Tour logistics: travel, lodging, per diems, freight."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.tours import get_stop, get_tour
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

TRAVEL_MODES = ("coach", "train", "flight", "van", "ferry", "other")
TRAVEL_STATUSES = ("planned", "booked", "completed", "cancelled")
TRAVEL_TRANSITIONS = {
    "planned": ("booked", "cancelled"),
    "booked": ("completed", "cancelled"),
    "completed": (),
    "cancelled": ("planned",),
}


@dataclass(frozen=True)
class TravelLeg(TimestampedRecord):
    tour_id: int
    from_place: str
    to_place: str
    mode: str
    departs_on: str
    departs_at: str | None
    arrives_on: str | None
    arrives_at: str | None
    passengers: int
    cost_cents: int | None
    status: str
    notes: str


_TRAVEL = Family("travel_legs", TravelLeg, "travel_leg")
_TRAVEL_SPECS: dict[str, FieldSpec] = {
    "from_place": ("text", 120),
    "to_place": ("text", 120),
    "mode": ("choice", TRAVEL_MODES),
    "passengers": ("int", (1, 500, False)),
    "cost_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}

get_leg = _TRAVEL.get
list_legs = _TRAVEL.child_lister(get_tour, "tour_id", "departs_on", status_choices=TRAVEL_STATUSES)
update_leg = _TRAVEL.updater(_TRAVEL_SPECS)
set_leg_status = status_setter(
    "travel_legs", "travel_leg", get_leg, TRAVEL_STATUSES, TRAVEL_TRANSITIONS
)
create_leg = _TRAVEL.child_creator(
    get_tour,
    "tour_id",
    _TRAVEL_SPECS,
    "from_place",
    "to_place",
    defaults={"mode": "coach", "passengers": 1},
    extra={"status": "planned", "departs_at": None, "arrives_at": None},
    dates=("departs_on", "arrives_on"),
    required_dates=("departs_on",),
)


LODGING_STATUSES = ("reserved", "confirmed", "checked_in", "checked_out", "cancelled")
LODGING_TRANSITIONS = {
    "reserved": ("confirmed", "cancelled"),
    "confirmed": ("checked_in", "cancelled"),
    "checked_in": ("checked_out",),
    "checked_out": (),
    "cancelled": ("reserved",),
}


@dataclass(frozen=True)
class Accommodation(TimestampedRecord):
    tour_stop_id: int
    property: str
    rooms: int
    checkin_on: str
    checkout_on: str
    rate_cents: int | None
    status: str
    notes: str


_LODGING = Family("accommodation", Accommodation, "accommodation")
_LODGING_SPECS: dict[str, FieldSpec] = {
    "property": ("text", 160),
    "rooms": ("int", (1, 500, False)),
    "rate_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}

get_lodging = _LODGING.get
list_lodging = _LODGING.child_lister(
    get_stop, "tour_stop_id", "checkin_on", status_choices=LODGING_STATUSES
)
update_lodging = _LODGING.updater(_LODGING_SPECS)
set_lodging_status = status_setter(
    "accommodation",
    "accommodation",
    get_lodging,
    LODGING_STATUSES,
    LODGING_TRANSITIONS,
)
create_lodging = _LODGING.child_creator(
    get_stop,
    "tour_stop_id",
    _LODGING_SPECS,
    "property",
    defaults={"rooms": 1},
    extra={"status": "reserved"},
    dates=("checkin_on", "checkout_on"),
    required_dates=("checkin_on", "checkout_on"),
)


PER_DIEM_STATUSES = ("accrued", "approved", "paid", "void")
PER_DIEM_TRANSITIONS = {
    "accrued": ("approved", "void"),
    "approved": ("paid", "void"),
    "paid": (),
    "void": ("accrued",),
}


@dataclass(frozen=True)
class PerDiem(TimestampedRecord):
    tour_id: int
    person_id: int
    starts_on: str
    ends_on: str
    rate_cents: int
    status: str
    notes: str


_PER_DIEMS = Family("per_diems", PerDiem, "per_diem")
_PER_DIEM_SPECS: dict[str, FieldSpec] = {
    "rate_cents": ("money_cents", (0, 1_000_000, False)),
    "notes": ("optional_text", 500),
}

get_per_diem = _PER_DIEMS.get
list_per_diems = _PER_DIEMS.child_lister(
    get_tour, "tour_id", "starts_on", status_choices=PER_DIEM_STATUSES
)
update_per_diem = _PER_DIEMS.updater(_PER_DIEM_SPECS)
set_per_diem_status = status_setter(
    "per_diems",
    "per_diem",
    get_per_diem,
    PER_DIEM_STATUSES,
    PER_DIEM_TRANSITIONS,
)
create_per_diem = _PER_DIEMS.child_creator(
    get_tour,
    "tour_id",
    _PER_DIEM_SPECS,
    defaults={"rate_cents": 0},
    extra={"status": "accrued"},
    dates=("starts_on", "ends_on"),
    required_dates=("starts_on", "ends_on"),
    refs=(("person_id", get_person),),
    required_refs=("person_id",),
)


FREIGHT_STATUSES = ("booked", "in_transit", "delivered", "cancelled")
FREIGHT_TRANSITIONS = {
    "booked": ("in_transit", "cancelled"),
    "in_transit": ("delivered",),
    "delivered": (),
    "cancelled": ("booked",),
}


@dataclass(frozen=True)
class Freight(TimestampedRecord):
    tour_id: int
    description: str
    carrier: str
    weight_kg: int | None
    cost_cents: int | None
    status: str
    notes: str


_FREIGHT = Family("freight", Freight, "freight")
_FREIGHT_SPECS: dict[str, FieldSpec] = {
    "description": ("text", 200),
    "carrier": ("optional_text", 120),
    "weight_kg": ("int", (0, 100000, False)),
    "cost_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}

get_freight = _FREIGHT.get
list_freight = _FREIGHT.child_lister(
    get_tour, "tour_id", "description", status_choices=FREIGHT_STATUSES
)
update_freight = _FREIGHT.updater(_FREIGHT_SPECS)
set_freight_status = status_setter(
    "freight", "freight", get_freight, FREIGHT_STATUSES, FREIGHT_TRANSITIONS
)
create_freight = _FREIGHT.child_creator(
    get_tour,
    "tour_id",
    _FREIGHT_SPECS,
    "description",
    extra={"status": "booked"},
)
