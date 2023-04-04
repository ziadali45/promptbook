"""CLI leaves for venues, bookings, and blackouts."""

from __future__ import annotations

from promptbook import venue_bookings, venues
from promptbook.cli_core import (
    actor_call,
    list_result,
    page_handler,
    record_handler,
    show_leaf,
)
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import register_leaves
from promptbook.cli_specs import (
    ACTIVE,
    CODE,
    ID,
    NAME,
    NOTES,
    WINDOW_ARGS,
    ArgSpec,
    Leaf,
    args_with,
    flag_value,
    id_choice_args,
    id_paging,
    list_args,
    spec_values,
)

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

VENUE_LEAVES: tuple[Leaf, ...] = register_leaves(
    entity="venue",
    specs=_VENUE,
    add_handler=record_handler(
        lambda a, c: actor_call(venues.create_venue, c, **spec_values(a, _VENUE))
    ),
    add_configure=args_with(_VENUE, required=("code", "name")),
    list_handler=page_handler(
        lambda a, c, limit, offset: venues.list_venues(
            _conn(c), active=flag_value(a.active), limit=limit, offset=offset
        ),
        ("id", "code", "name", "city", "capacity", "active"),
    ),
    list_configure=list_args((ACTIVE,)),
    getter=venues.get_venue,
    updater=venues.update_venue,
    set_active=venues.set_venue_active,
    extra=(
        (
        "capacity",
        "capacity summary by city",
        lambda a, c: list_result(
            venues.capacity_summary(_conn(c)), ("city", "venues", "capacity")
        ),
        args_with(()),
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

_BOOKING: tuple[ArgSpec, ...] = (
    ("booking_on", "text", None),
    ("starts_at", "text", None),
    ("ends_at", "text", None),
    ("production_id", "int", None),
    ("purpose", "choice", venues.PURPOSES),
    ("status", "choice", venues.BOOKING_STATUSES),
    NOTES,
)

BOOKING_LEAVES: tuple[Leaf, ...] = (
    (
        "book",
        "book a venue window",
        record_handler(
            lambda a, c: actor_call(
                venue_bookings.book_venue,
                c,
                a.id,
                booking_on=a.booking_on,
                starts_at=a.starts_at,
                ends_at=a.ends_at,
                production_id=a.production_id,
                purpose=a.purpose,
                status=a.status,
                notes=a.notes,
            )
        ),
        args_with(
            _BOOKING,
            ID,
            required=("id", "booking_on", "starts_at", "ends_at"),
        ),
    ),
    (
        "list",
        "list venue bookings",
        page_handler(
            lambda a, c, limit, offset: venue_bookings.list_bookings(
                _conn(c), a.id, status=a.status, limit=limit, offset=offset
            ),
            ("id", "booking_on", "starts_at", "ends_at", "purpose", "status"),
        ),
        id_choice_args("status", venues.BOOKING_STATUSES),
    ),
    show_leaf("show", "venue booking", venue_bookings.get_booking),
    (
        "status",
        "set booking status",
        record_handler(
            lambda a, c: actor_call(
                venue_bookings.set_booking_status, c, a.id, status=a.status
            )
        ),
        args_with(
            (("status", "choice", venues.BOOKING_STATUSES),),
            ID,
            required=("id", "status"),
        ),
    ),
)

BOOKING_REPORT_LEAVES: tuple[Leaf, ...] = (
    (
        "blackout",
        "add a venue blackout",
        record_handler(
            lambda a, c: actor_call(
                venue_bookings.add_blackout,
                c,
                a.id,
                starts_on=a.starts_on,
                ends_on=a.ends_on,
                reason=a.reason or "",
            )
        ),
        args_with(
            (
                ("starts_on", "text", None),
                ("ends_on", "text", None),
                ("reason", "text", None),
            ),
            ID,
            required=("id", "starts_on", "ends_on"),
        ),
    ),
    (
        "blackouts",
        "list venue blackouts",
        page_handler(
            lambda a, c, limit, offset: venue_bookings.list_blackouts(
                _conn(c), a.id, limit=limit, offset=offset
            ),
            ("id", "starts_on", "ends_on", "reason"),
        ),
        id_paging,
    ),
    (
        "between",
        "bookings in a window",
        lambda a, c: list_result(
            venue_bookings.bookings_between(
                _conn(c), since=a.since, until=a.until
            ),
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
        WINDOW_ARGS,
    ),
    (
        "utilisation",
        "venue utilisation in a window",
        lambda a, c: list_result(
            venue_bookings.venue_utilisation(
                _conn(c), since=a.since, until=a.until
            ),
            ("venue_code", "venue_name", "bookings", "confirmed"),
        ),
        WINDOW_ARGS,
    ),
)
