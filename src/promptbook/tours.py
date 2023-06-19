"""Touring: tours, stops, travel, lodging, and settlement."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_window
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields
from promptbook.venues import get_venue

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


def create_stop(
    conn: Conn,
    tour_id: int,
    *,
    actor: str,
    arrives_on: str,
    departs_on: str,
    venue_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> TourStop:
    get_tour(conn, tour_id)
    if venue_id is not None:
        get_venue(conn, venue_id)
    start, end = parse_window(arrives_on, departs_on)
    clash = conn.execute(
        """
        SELECT id FROM tour_stops
        WHERE tour_id = ? AND status != 'cancelled'
          AND arrives_on <= ? AND departs_on >= ?
        """,
        (tour_id, end.isoformat(), start.isoformat()),
    ).fetchone()
    if clash is not None:
        raise conflict("tour_stop_overlap", "tour stops cannot overlap")
    cleaned = clean_fields(values, _STOP_SPECS, partial=False)
    cleaned["split_bp"] = cleaned.get("split_bp") or 0
    row = {
        **cleaned,
        "tour_id": tour_id,
        "venue_id": venue_id,
        "arrives_on": start.isoformat(),
        "departs_on": end.isoformat(),
        "status": "planned",
    }
    return _STOPS.create(conn, row, actor, now)


def tour_settlement(conn: Conn, tour_id: int) -> list[dict[str, Any]]:
    """Guarantee versus box-office split, per stop.

    The company is owed the greater of the guarantee and
    its split share of the recorded box office; both
    figures stay visible so the settlement can be checked
    against the venue statement line by line.
    """
    get_tour(conn, tour_id)
    rows = query_dicts(
        conn,
        """
        SELECT s.id AS stop_id, s.city, v.name AS venue_name,
               s.arrives_on, s.departs_on, s.status,
               s.guarantee_cents, s.split_bp, s.box_office_cents
        FROM tour_stops s
        LEFT JOIN venues v ON v.id = s.venue_id
        WHERE s.tour_id = ? AND s.status != 'cancelled'
        ORDER BY s.arrives_on
        """,
        (tour_id,),
    )
    for row in rows:
        guarantee = int(row["guarantee_cents"] or 0)
        share = int(row["box_office_cents"] or 0) * int(row["split_bp"]) // 10000
        row["split_cents"] = share
        row["due_cents"] = max(guarantee, share)
    return rows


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
list_legs = _TRAVEL.child_lister(
    get_tour, "tour_id", "departs_on", status_choices=TRAVEL_STATUSES
)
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
    "accommodation", "accommodation", get_lodging,
    LODGING_STATUSES, LODGING_TRANSITIONS,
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
    "per_diems", "per_diem", get_per_diem,
    PER_DIEM_STATUSES, PER_DIEM_TRANSITIONS,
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


def tour_costs(conn: Conn, tour_id: int) -> dict[str, Any]:
    """Tour cost lines in cents, beside settlement due.

    Lodging is rooms x nights x nightly rate; per diems
    are inclusive days x daily rate. Cancelled and void
    rows never count, so the total is money the tour
    actually commits.
    """
    get_tour(conn, tour_id)
    row = conn.execute(
        """
        SELECT
          (SELECT COALESCE(SUM(cost_cents), 0) FROM travel_legs
           WHERE tour_id = ? AND status != 'cancelled') AS travel_cents,
          (SELECT COALESCE(SUM(a.rooms
               * CAST(julianday(a.checkout_on)
                      - julianday(a.checkin_on) AS INTEGER)
               * COALESCE(a.rate_cents, 0)), 0)
           FROM accommodation a
           JOIN tour_stops s ON s.id = a.tour_stop_id
           WHERE s.tour_id = ? AND a.status != 'cancelled')
              AS lodging_cents,
          (SELECT COALESCE(SUM(
               (CAST(julianday(ends_on) - julianday(starts_on)
                     AS INTEGER) + 1) * rate_cents), 0)
           FROM per_diems
           WHERE tour_id = ? AND status != 'void') AS per_diem_cents,
          (SELECT COALESCE(SUM(cost_cents), 0) FROM freight
           WHERE tour_id = ? AND status != 'cancelled') AS freight_cents
        """,
        (tour_id, tour_id, tour_id, tour_id),
    ).fetchone()
    costs = {key: int(value) for key, value in dict(row).items()}
    costs["total_cents"] = sum(costs.values())
    costs["settlement_due_cents"] = sum(
        int(stop["due_cents"]) for stop in tour_settlement(conn, tour_id)
    )
    costs["net_cents"] = costs["settlement_due_cents"] - costs["total_cents"]
    return {"tour_id": tour_id, **costs}
