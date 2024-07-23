"""Company vehicles and their bookings.

A vehicle cannot be double-booked: overlapping live
bookings are refused, and a vehicle whose insurance or
inspection has lapsed cannot be booked past the lapse.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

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
