"""CLI leaves for storage, keys, and sponsors.

Split from the operations leaves module at the asset seam:
workshops and literary leaves stay in ``cli_operations``.
"""

from __future__ import annotations

from promptbook import keys, sponsors, storage, vehicles
from promptbook.cli_core import actor_call, record_handler
from promptbook.cli_register import child_leaves, register_family_leaves, stateful_leaves
from promptbook.cli_report_leaves import (
    as_of_report_leaf,
    plain_report_leaf,
    window_report_leaf,
)
from promptbook.cli_specs import CODE, ID, NAME, NOTES, ArgSpec, Leaf, args_with

_UNIT: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("location", "text", None),
    ("capacity_items", "int", None),
    ("monthly_cost_cents", "text", None),
    NOTES,
)

UNIT_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="storage unit",
    specs=_UNIT,
    creator=storage.create_unit,
    lister=storage.list_units,
    getter=storage.get_unit,
    updater=storage.update_unit,
    set_active=storage.set_unit_active,
    list_fields=("id", "code", "name", "location", "capacity_items", "active"),
    add_required=("code", "name"),
    extra=(
        plain_report_leaf(
            "summary",
            "storage unit summary",
            storage.unit_summary,
            ("unit_id", "code", "capacity_items", "held_items", "monthly_cost_cents"),
        ),
    ),
)

_ITEM: tuple[ArgSpec, ...] = (
    ("label", "text", None),
    ("quantity", "int", None),
    NOTES,
)

STORED_ITEM_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="stored item",
    specs=_ITEM,
    creator=storage.store_item,
    lister=storage.list_items,
    getter=storage.get_item,
    updater=storage.update_item,
    statuses=storage.ITEM_STATUSES,
    setter=storage.set_item_status,
    list_fields=("id", "label", "quantity", "stored_on", "status"),
    add_specs=(("stored_on", "text", None), ("production_id", "int", None)),
    add_required=("label", "stored_on"),
    status_specs=(("removed_on", "text", None),),
)

_KEY: tuple[ArgSpec, ...] = (
    CODE,
    ("label", "text", None),
    ("venue", "text", None),
    ("copies", "int", None),
    NOTES,
)

KEY_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="access key",
    specs=_KEY,
    creator=keys.create_key,
    lister=keys.list_keys,
    getter=keys.get_key,
    updater=keys.update_key,
    set_active=keys.set_key_active,
    list_fields=("id", "code", "label", "venue", "copies", "active"),
    add_required=("code", "label"),
    extra=(
        plain_report_leaf(
            "out",
            "copies out per key",
            keys.keys_out,
            ("key_id", "code", "copies", "copies_out", "copies_lost"),
        ),
        as_of_report_leaf(
            "overdue",
            "overdue key loans",
            keys.overdue_loans,
            ("loan_id", "key_code", "holder", "due_on", "days_overdue"),
        ),
    ),
)

_LOAN: tuple[ArgSpec, ...] = (("holder", "text", None), NOTES)

LOAN_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="key loan",
    specs=_LOAN,
    creator=keys.issue_key,
    lister=keys.list_loans,
    getter=keys.get_loan,
    updater=keys.update_loan,
    statuses=keys.LOAN_STATUSES,
    setter=keys.set_loan_status,
    list_fields=("id", "holder", "issued_on", "due_on", "returned_on", "status"),
    add_specs=(
        ("issued_on", "text", None),
        ("due_on", "text", None),
        ("person_id", "int", None),
    ),
    add_required=("holder", "issued_on"),
    status_specs=(("returned_on", "text", None),),
)

_SPONSOR: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("contact", "text", None),
    ("tier", "choice", sponsors.TIERS),
    ("pledged_cents", "text", None),
    NOTES,
)

SPONSOR_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="sponsor",
    specs=_SPONSOR,
    creator=sponsors.create_sponsor,
    lister=sponsors.list_sponsors,
    getter=sponsors.get_sponsor,
    updater=sponsors.update_sponsor,
    statuses=sponsors.SPONSOR_STATUSES,
    setter=sponsors.set_sponsor_status,
    list_fields=("id", "code", "name", "tier", "pledged_cents", "received_cents", "status"),
    add_specs=(("starts_on", "text", None), ("ends_on", "text", None)),
    add_required=("code", "name"),
    extra=(
        (
            "receive",
            "record sponsorship received",
            record_handler(
                lambda a, c: actor_call(
                    sponsors.receive_sponsorship, c, a.id, amount_cents=a.amount_cents
                )
            ),
            args_with((("amount_cents", "int", None),), ID, required=("id", "amount_cents")),
        ),
        plain_report_leaf(
            "tiers",
            "pledges by sponsor tier",
            sponsors.tier_summary,
            ("tier", "sponsors", "pledged_cents", "received_cents", "outstanding_cents"),
        ),
        as_of_report_leaf(
            "benefits-due",
            "promised benefits due",
            sponsors.benefits_due,
            ("benefit_id", "sponsor_name", "benefit", "due_on"),
        ),
    ),
)

_BENEFIT: tuple[ArgSpec, ...] = (("benefit", "text", None), NOTES)

BENEFIT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="sponsor benefit",
    specs=_BENEFIT,
    creator=sponsors.promise_benefit,
    lister=sponsors.list_benefits,
    getter=sponsors.get_benefit,
    updater=sponsors.update_benefit,
    statuses=sponsors.BENEFIT_STATUSES,
    setter=sponsors.set_benefit_status,
    list_fields=("id", "benefit", "due_on", "delivered_on", "status"),
    add_specs=(("due_on", "text", None), ("production_id", "int", None)),
    add_required=("benefit",),
    status_specs=(("delivered_on", "text", None),),
)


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
