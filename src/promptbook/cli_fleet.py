"""CLI leaves for the vehicle fleet and its bookings.

Split from the asset leaves module at the fleet seam:
storage, keys, and sponsors stay in ``cli_assets``.
"""

from __future__ import annotations

from promptbook import vehicles
from promptbook.cli_register import child_leaves, register_family_leaves
from promptbook.cli_report_leaves import as_of_report_leaf, window_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_VEHICLE: tuple[ArgSpec, ...] = (
    CODE,
    ("label", "text", None),
    ("kind", "choice", vehicles.VEHICLE_KINDS),
    ("seats", "int", None),
    ("load_kg", "int", None),
    ("registration", "text", None),
    NOTES,
)

VEHICLE_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="vehicle",
    specs=_VEHICLE,
    creator=vehicles.create_vehicle,
    lister=vehicles.list_vehicles,
    getter=vehicles.get_vehicle,
    updater=vehicles.update_vehicle,
    set_active=vehicles.set_vehicle_active,
    list_fields=("id", "code", "label", "kind", "seats", "active"),
    add_required=("code", "label"),
    add_specs=(
        ("insured_until", "text", None),
        ("inspected_until", "text", None),
    ),
    extra=(
        window_report_leaf(
            "utilisation",
            "booked days and distance per vehicle",
            vehicles.vehicle_utilisation,
            ("vehicle_id", "code", "bookings", "booked_days", "distance_km"),
        ),
        as_of_report_leaf(
            "cover-expiring",
            "insurance or inspection lapsing soon",
            vehicles.cover_expiring,
            ("vehicle_id", "code", "insured_until", "inspected_until", "days_left"),
        ),
        as_of_report_leaf(
            "out",
            "vehicles currently out",
            vehicles.bookings_out,
            ("booking_id", "vehicle_code", "driver", "ends_on", "days_overdue"),
        ),
    ),
)

_BOOKING: tuple[ArgSpec, ...] = (
    ("driver", "text", None),
    ("purpose", "text", None),
    ("odometer_start", "int", None),
    ("odometer_end", "int", None),
    NOTES,
)

VEHICLE_BOOKING_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="vehicle booking",
    specs=_BOOKING,
    creator=vehicles.book_vehicle,
    lister=vehicles.list_bookings,
    getter=vehicles.get_booking,
    updater=vehicles.update_booking,
    statuses=vehicles.BOOKING_STATUSES,
    setter=vehicles.set_booking_status,
    list_fields=("id", "driver", "starts_on", "ends_on", "status"),
    add_specs=(
        ("starts_on", "text", None),
        ("ends_on", "text", None),
        ("production_id", "int", None),
    ),
    add_required=("starts_on", "ends_on"),
    status_specs=(("odometer_end", "int", None),),
)
