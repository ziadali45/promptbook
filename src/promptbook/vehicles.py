"""Company vehicles and their bookings.

A vehicle cannot be double-booked: overlapping live
bookings are refused, and a vehicle whose insurance or
inspection has lapsed cannot be booked past the lapse.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

VEHICLE_KINDS = ("van", "truck", "car", "minibus", "trailer")
BOOKING_STATUSES = ("booked", "out", "returned", "cancelled")
BOOKING_TRANSITIONS = {
    "booked": ("out", "cancelled"),
    "out": ("returned",),
    "returned": (),
    "cancelled": (),
}


@dataclass(frozen=True)
class Vehicle(TimestampedRecord):
    code: str
    label: str
    kind: str
    seats: int
    load_kg: int
    registration: str
    insured_until: str | None
    inspected_until: str | None
    notes: str
    active: int


_VEHICLES = Family("vehicles", Vehicle, "vehicle")
_VEHICLE_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "label": ("text", 160),
    "kind": ("choice", VEHICLE_KINDS),
    "seats": ("int", (0, 100, False)),
    "load_kg": ("int", (0, 50000, False)),
    "registration": ("optional_text", 32),
    "notes": ("optional_text", 500),
}
get_vehicle = _VEHICLES.get


def create_vehicle(
    conn: Conn,
    *,
    actor: str,
    insured_until: str | None = None,
    inspected_until: str | None = None,
    now: Stamp = None,
    **values: Any,
) -> Vehicle:
    """Register a vehicle with its cover expiry dates."""
    cleaned = clean_fields(values, _VEHICLE_SPECS, partial=False)
    require_present(cleaned, "vehicle", "code", "label")
    insured = parse_date("insured_until", insured_until) if insured_until else None
    inspected = parse_date("inspected_until", inspected_until) if inspected_until else None
    row = {
        **cleaned,
        "kind": cleaned.get("kind") or "van",
        "seats": cleaned.get("seats") or 0,
        "load_kg": cleaned.get("load_kg") or 0,
        "insured_until": insured.isoformat() if insured else None,
        "inspected_until": inspected.isoformat() if inspected else None,
        "active": 1,
    }
    return _VEHICLES.create(conn, row, actor, now, unique_field="code")


list_vehicles = _VEHICLES.lister("code")
update_vehicle = _VEHICLES.updater(_VEHICLE_SPECS, unique_field="code")
set_vehicle_active = _VEHICLES.active


@dataclass(frozen=True)
class VehicleBooking(TimestampedRecord):
    vehicle_id: int
    production_id: int | None
    driver: str
    starts_on: str
    ends_on: str
    purpose: str
    odometer_start: int | None
    odometer_end: int | None
    status: str
    notes: str


_BOOKINGS = Family("vehicle_bookings", VehicleBooking, "vehicle_booking")
_BOOKING_SPECS: dict[str, FieldSpec] = {
    "driver": ("optional_text", 160),
    "purpose": ("optional_text", 300),
    "odometer_start": ("int", (0, 2000000, False)),
    "odometer_end": ("int", (0, 2000000, False)),
    "notes": ("optional_text", 500),
}
list_bookings = _BOOKINGS.child_lister(get_vehicle, "vehicle_id", "starts_on", BOOKING_STATUSES)
get_booking = _BOOKINGS.get
update_booking = _BOOKINGS.updater(_BOOKING_SPECS)


def _check_cover(vehicle: Vehicle, starts_on: str, ends_on: str) -> None:
    for label, until in (
        ("insurance", vehicle.insured_until),
        ("inspection", vehicle.inspected_until),
    ):
        if until is not None and ends_on > until:
            raise conflict(
                "vehicle_cover_lapsed",
                f"{label} for {vehicle.code} ends {until}, before the booking ends {ends_on}",
            )
    if ends_on < starts_on:
        raise conflict("vehicle_booking_window", "booking ends before it starts")


def book_vehicle(
    conn: Conn,
    vehicle_id: int,
    *,
    actor: str,
    starts_on: str,
    ends_on: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> VehicleBooking:
    """Book a vehicle, refusing overlaps and lapsed cover."""
    cleaned = clean_fields(values, _BOOKING_SPECS, partial=False)
    start = parse_date("starts_on", starts_on).isoformat()
    finish = parse_date("ends_on", ends_on).isoformat()
    with mutation(conn, actor, now):
        vehicle = get_vehicle(conn, vehicle_id)
        if not vehicle.active:
            raise conflict("vehicle_inactive", f"vehicle {vehicle.code} is inactive")
        _check_cover(vehicle, start, finish)
        clash = query_dicts(
            conn,
            """
            SELECT id FROM vehicle_bookings
            WHERE vehicle_id = ? AND status IN ('booked', 'out')
              AND starts_on <= ? AND ends_on >= ?
            """,
            (vehicle_id, finish, start),
        )
        if clash:
            raise conflict(
                "vehicle_double_booked",
                f"vehicle {vehicle.code} is already booked then",
            )
        row = {
            **cleaned,
            "vehicle_id": vehicle_id,
            "production_id": production_id,
            "starts_on": start,
            "ends_on": finish,
            "status": "booked",
        }
        return _BOOKINGS.create(conn, row, actor, now)
