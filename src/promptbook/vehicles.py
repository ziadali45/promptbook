"""Company vehicles and their bookings.

A vehicle cannot be double-booked: overlapping live
bookings are refused, and a vehicle whose insurance or
inspection has lapsed cannot be booked past the lapse.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date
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
