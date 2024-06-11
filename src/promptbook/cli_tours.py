"""CLI leaves for touring families."""

from __future__ import annotations

from promptbook import tour_logistics, tours
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import child_leaves
from promptbook.cli_report_leaves import id_report_leaf
from promptbook.cli_specs import CODE, ID_ARGS, NAME, NOTES, ArgSpec, Leaf

_TOUR: tuple[ArgSpec, ...] = (CODE, NAME, NOTES)

TOUR_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="tour",
    specs=_TOUR,
    creator=tours.create_tour,
    lister=tours.list_tours,
    getter=tours.get_tour,
    updater=tours.update_tour,
    statuses=tours.STATUSES,
    setter=tours.set_tour_status,
    list_fields=("id", "code", "name", "status", "starts_on"),
    add_specs=(("starts_on", "text", None), ("ends_on", "text", None)),
    add_required=("code", "name"),
    extra=(
        id_report_leaf(
            "settlement",
            "settlement per stop",
            tours.tour_settlement,
            ("stop_id", "city", "guarantee_cents", "split_cents", "due_cents"),
        ),
        (
            "costs",
            "tour costs and net",
            lambda a, c: tours.tour_costs(_conn(c), a.id),
            ID_ARGS,
        ),
    ),
)

_STOP: tuple[ArgSpec, ...] = (
    ("city", "text", None),
    ("guarantee_cents", "text", None),
    ("split_bp", "int", None),
    ("box_office_cents", "text", None),
    NOTES,
)

STOP_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="tour stop",
    specs=_STOP,
    creator=tours.create_stop,
    lister=tours.list_stops,
    getter=tours.get_stop,
    updater=tours.update_stop,
    statuses=tours.STOP_STATUSES,
    setter=tours.set_stop_status,
    list_fields=("id", "city", "arrives_on", "departs_on", "status"),
    add_specs=(
        ("arrives_on", "text", None),
        ("departs_on", "text", None),
        ("venue_id", "int", None),
    ),
    add_required=("arrives_on", "departs_on"),
)

_LEG: tuple[ArgSpec, ...] = (
    ("from_place", "text", None),
    ("to_place", "text", None),
    ("mode", "choice", tour_logistics.TRAVEL_MODES),
    ("passengers", "int", None),
    ("cost_cents", "text", None),
    NOTES,
)

LEG_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="travel leg",
    specs=_LEG,
    creator=tour_logistics.create_leg,
    lister=tour_logistics.list_legs,
    getter=tour_logistics.get_leg,
    updater=tour_logistics.update_leg,
    statuses=tour_logistics.TRAVEL_STATUSES,
    setter=tour_logistics.set_leg_status,
    list_fields=("id", "from_place", "to_place", "mode", "departs_on", "status"),
    add_specs=(("departs_on", "text", None), ("arrives_on", "text", None)),
    add_required=("from_place", "to_place", "departs_on"),
)

_LODGING: tuple[ArgSpec, ...] = (
    ("property", "text", None),
    ("rooms", "int", None),
    ("rate_cents", "text", None),
    NOTES,
)

LODGING_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="accommodation",
    specs=_LODGING,
    creator=tour_logistics.create_lodging,
    lister=tour_logistics.list_lodging,
    getter=tour_logistics.get_lodging,
    updater=tour_logistics.update_lodging,
    statuses=tour_logistics.LODGING_STATUSES,
    setter=tour_logistics.set_lodging_status,
    list_fields=("id", "property", "rooms", "checkin_on", "status"),
    add_specs=(("checkin_on", "text", None), ("checkout_on", "text", None)),
    add_required=("property", "checkin_on", "checkout_on"),
)

_PER_DIEM: tuple[ArgSpec, ...] = (("rate_cents", "text", None), NOTES)

PER_DIEM_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="per diem",
    specs=_PER_DIEM,
    creator=tour_logistics.create_per_diem,
    lister=tour_logistics.list_per_diems,
    getter=tour_logistics.get_per_diem,
    updater=tour_logistics.update_per_diem,
    statuses=tour_logistics.PER_DIEM_STATUSES,
    setter=tour_logistics.set_per_diem_status,
    list_fields=("id", "person_id", "starts_on", "ends_on", "rate_cents", "status"),
    add_specs=(
        ("person_id", "int", None),
        ("starts_on", "text", None),
        ("ends_on", "text", None),
    ),
    add_required=("person_id", "starts_on", "ends_on"),
)

_FREIGHT: tuple[ArgSpec, ...] = (
    ("description", "text", None),
    ("carrier", "text", None),
    ("weight_kg", "int", None),
    ("cost_cents", "text", None),
    NOTES,
)

FREIGHT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="freight",
    specs=_FREIGHT,
    creator=tour_logistics.create_freight,
    lister=tour_logistics.list_freight,
    getter=tour_logistics.get_freight,
    updater=tour_logistics.update_freight,
    statuses=tour_logistics.FREIGHT_STATUSES,
    setter=tour_logistics.set_freight_status,
    list_fields=("id", "description", "carrier", "cost_cents", "status"),
    add_required=("description",),
)
