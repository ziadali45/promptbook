"""CLI leaves for front of house families."""

from __future__ import annotations

from promptbook import front_house, merchandise
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import (
    as_of_report_leaf,
    child_leaves,
    plain_report_leaf,
    register_family_leaves,
    stateful_leaves,
)
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf, args_with, defaulted

_SHIFT: tuple[ArgSpec, ...] = (
    ("role", "choice", front_house.USHER_ROLES),
    NOTES,
)

SHIFT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="usher shift",
    specs=_SHIFT,
    creator=front_house.create_shift,
    lister=front_house.list_shifts,
    getter=front_house.get_shift,
    updater=front_house.update_shift,
    statuses=front_house.SHIFT_STATUSES,
    setter=front_house.set_shift_status,
    list_fields=("id", "person_id", "role", "starts_at", "ends_at", "status"),
    add_specs=(
        ("person_id", "int", None),
        ("starts_at", "text", None),
        ("ends_at", "text", None),
    ),
    add_required=("person_id", "starts_at", "ends_at"),
)


_INCIDENT: tuple[ArgSpec, ...] = (
    ("kind", "choice", front_house.INCIDENT_KINDS),
    ("severity", "choice", front_house.SEVERITIES),
    ("description", "text", None),
    NOTES,
)

INCIDENT_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="house incident",
    specs=_INCIDENT,
    creator=front_house.create_incident,
    lister=front_house.list_incidents,
    getter=front_house.get_incident,
    updater=front_house.update_incident,
    statuses=front_house.INCIDENT_STATUSES,
    setter=front_house.set_incident_status,
    list_fields=("id", "reported_on", "kind", "severity", "status"),
    add_specs=(("reported_on", "text", None), ("performance_id", "int", None)),
    add_required=("reported_on", "kind", "description"),
    extra=(
        as_of_report_leaf(
            "open",
            "open incidents by severity and age",
            front_house.open_incidents,
            ("incident_id", "reported_on", "kind", "severity", "days_open"),
        ),
    ),
)


_LOST: tuple[ArgSpec, ...] = (
    ("description", "text", None),
    ("location", "text", None),
    ("claimed_by", "text", None),
    NOTES,
)

LOST_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="lost property item",
    specs=_LOST,
    creator=front_house.create_lost_property,
    lister=front_house.list_lost_property,
    getter=front_house.get_lost_property,
    updater=front_house.update_lost_property,
    statuses=front_house.LOST_STATUSES,
    setter=front_house.set_lost_property_status,
    list_fields=("id", "found_on", "description", "location", "status"),
    add_specs=(("found_on", "text", None),),
    add_required=("found_on", "description"),
    status_specs=(("claimed_by", "text", None),),
    extra=(
        (
            "stale",
            "held items past a threshold",
            lambda a, c: list_result(
                front_house.stale_lost_property(
                    _conn(c), as_of=a.as_of, days=defaulted(a.days, 90)
                ),
                ("item_id", "found_on", "description", "days_held"),
            ),
            args_with(
                (("as_of", "text", None), ("days", "int", None)),
                required=("as_of",),
            ),
        ),
    ),
)


_MERCH: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("price_cents", "text", None),
    ("stock", "int", None),
    NOTES,
)

MERCH_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="merchandise line",
    specs=_MERCH,
    creator=merchandise.create_merchandise,
    lister=merchandise.list_merchandise,
    getter=merchandise.get_merchandise,
    updater=merchandise.update_merchandise,
    set_active=merchandise.set_merchandise_active,
    list_fields=("id", "code", "name", "price_cents", "stock", "active"),
    add_required=("code", "name"),
    extra=(
        plain_report_leaf(
            "summary",
            "merchandise units and revenue",
            merchandise.merch_summary,
            ("code", "name", "stock", "units_sold", "revenue_cents"),
        ),
    ),
)

_SALE: tuple[ArgSpec, ...] = (
    ("channel", "choice", merchandise.MERCH_CHANNELS),
    NOTES,
)

MERCH_SALE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="merchandise sale",
    specs=_SALE,
    creator=merchandise.sell_merchandise,
    lister=merchandise.list_merch_sales,
    getter=merchandise.get_merch_sale,
    updater=merchandise.update_merch_sale,
    statuses=(),
    setter=None,
    list_fields=("id", "sold_on", "quantity", "total_cents", "channel"),
    add_specs=(
        ("sold_on", "text", None),
        ("performance_id", "int", None),
        ("quantity", "int", None),
    ),
    add_required=("sold_on",),
    add_name="sell",
)
