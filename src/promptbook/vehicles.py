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


def _booking_guard(conn: Conn, booking: VehicleBooking, target: str, extra: dict[str, Any]) -> None:
    if target == "returned":
        end = extra.get("odometer_end", booking.odometer_end)
        start = booking.odometer_start
        if end is not None and start is not None and int(end) < start:
            raise conflict(
                "vehicle_odometer_backwards",
                "return odometer cannot be below the start reading",
            )


set_booking_status = status_setter(
    "vehicle_bookings",
    "vehicle_booking",
    get_booking,
    BOOKING_STATUSES,
    BOOKING_TRANSITIONS,
    guard=_booking_guard,
)


def vehicle_utilisation(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Booked days and distance per vehicle in a window."""
    start = parse_date("since", since).isoformat()
    end = parse_date("until", until).isoformat()
    return query_dicts(
        conn,
        """
        SELECT v.id AS vehicle_id, v.code, v.label, v.kind,
               COUNT(b.id) AS bookings,
               COALESCE(SUM(CAST(julianday(b.ends_on)
                                 - julianday(b.starts_on) + 1
                            AS INTEGER)), 0) AS booked_days,
               COALESCE(SUM(CASE WHEN b.odometer_end IS NOT NULL
                                  AND b.odometer_start IS NOT NULL
                            THEN b.odometer_end - b.odometer_start
                            ELSE 0 END), 0) AS distance_km
        FROM vehicles v
        LEFT JOIN vehicle_bookings b
          ON b.vehicle_id = v.id AND b.status != 'cancelled'
         AND b.starts_on <= ? AND b.ends_on >= ?
        GROUP BY v.id, v.code, v.label, v.kind
        ORDER BY booked_days DESC, v.code
        """,
        (end, start),
    )


def cover_expiring(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Vehicles whose insurance or inspection lapses soon."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT id AS vehicle_id, code, label, insured_until,
               inspected_until,
               CAST(julianday(MIN(COALESCE(insured_until, '9999-12-31'),
                                  COALESCE(inspected_until,
                                           '9999-12-31')))
                    - julianday(?) AS INTEGER) AS days_left
        FROM vehicles
        WHERE active = 1
          AND ((insured_until IS NOT NULL AND insured_until <=
                date(?, '+60 days'))
               OR (inspected_until IS NOT NULL AND inspected_until <=
                   date(?, '+60 days')))
        ORDER BY days_left, code
        """,
        (day, day, day),
    )


def bookings_out(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Vehicles currently out, flagging overdue returns."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT b.id AS booking_id, v.code AS vehicle_code,
               b.driver, b.starts_on, b.ends_on, b.purpose,
               CAST(julianday(?) - julianday(b.ends_on) AS INTEGER)
                   AS days_overdue
        FROM vehicle_bookings b
        JOIN vehicles v ON v.id = b.vehicle_id
        WHERE b.status = 'out'
        ORDER BY b.ends_on, v.code
        """,
        (day,),
    )
