"""CLI leaves for venues, bookings, and blackouts."""

from __future__ import annotations

from promptbook import venue_bookings, venues
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import (
    child_leaves,
    plain_report_leaf,
    register_family_leaves,
    window_report_leaf,
)
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf, args_with

_VENUE: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("city", "text", None),
    ("address", "text", None),
    ("capacity", "int", None),
    ("stage_width_cm", "int", None),
    ("stage_depth_cm", "int", None),
    ("hire_cost_cents", "text", None),
    ("contact_name", "text", None),
    ("contact_email", "text", None),
    ("contact_phone", "text", None),
    ("access_notes", "text", None),
    NOTES,
)

VENUE_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="venue",
    specs=_VENUE,
    creator=venues.create_venue,
    lister=venues.list_venues,
    getter=venues.get_venue,
    updater=venues.update_venue,
    set_active=venues.set_venue_active,
    list_fields=("id", "code", "name", "city", "capacity", "active"),
    add_required=("code", "name"),
    extra=(
        plain_report_leaf(
            "capacity",
            "capacity summary by city",
            venues.capacity_summary,
            ("city", "venues", "capacity"),
        ),
        (
            "fitting",
            "venues fitting capacity and stage width",
            lambda a, c: list_result(
                venues.venues_fitting(
                    _conn(c),
                    min_capacity=a.min_capacity,
                    min_width_cm=a.min_width_cm or 0,
                ),
                ("venue_id", "code", "name", "city", "capacity", "stage_width_cm"),
            ),
            args_with(
                (("min_capacity", "int", None), ("min_width_cm", "int", None)),
                required=("min_capacity",),
            ),
        ),
    ),
)

_BOOKING: tuple[ArgSpec, ...] = (("purpose", "choice", venues.PURPOSES), NOTES)

BOOKING_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="venue booking",
    specs=_BOOKING,
    creator=venue_bookings.book_venue,
    lister=venue_bookings.list_bookings,
    getter=venue_bookings.get_booking,
    updater=venue_bookings.update_booking,
    statuses=venues.BOOKING_STATUSES,
    setter=venue_bookings.set_booking_status,
    list_fields=("id", "booking_on", "starts_at", "ends_at", "purpose", "status"),
    add_specs=(
        ("booking_on", "text", None),
        ("starts_at", "text", None),
        ("ends_at", "text", None),
        ("production_id", "int", None),
        ("status", "choice", venues.BOOKING_STATUSES),
    ),
    add_required=("booking_on", "starts_at", "ends_at"),
    add_name="book",
)

BOOKING_REPORT_LEAVES: tuple[Leaf, ...] = (
    *child_leaves(
        entity="venue blackout",
        specs=(("reason", "text", None),),
        creator=venue_bookings.add_blackout,
        lister=venue_bookings.list_blackouts,
        getter=venue_bookings.get_blackout,
        updater=venue_bookings.update_blackout,
        statuses=(),
        setter=None,
        list_fields=("id", "starts_on", "ends_on", "reason"),
        add_specs=(("starts_on", "text", None), ("ends_on", "text", None)),
        add_required=("starts_on", "ends_on"),
        add_name="blackout",
        list_name="blackouts",
        show_name="blackout-show",
        update_name="blackout-update",
    ),
    window_report_leaf(
        "between",
        "bookings in a window",
        venue_bookings.bookings_between,
        (
            "booking_id",
            "venue_code",
            "production_code",
            "booking_on",
            "starts_at",
            "ends_at",
            "purpose",
            "status",
        ),
    ),
    window_report_leaf(
        "utilisation",
        "venue utilisation in a window",
        venue_bookings.venue_utilisation,
        ("venue_code", "venue_name", "bookings", "confirmed"),
    ),
)
