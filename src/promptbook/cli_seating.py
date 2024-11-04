"""CLI leaves for seat sections and holds."""

from __future__ import annotations

from promptbook import seating
from promptbook.cli_register import child_leaves, register_family_leaves
from promptbook.cli_report_leaves import as_of_report_leaf, id_report_leaf
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf

_SECTION: tuple[ArgSpec, ...] = (
    CODE,
    NAME,
    ("capacity", "int", None),
    ("price_cents", "text", None),
    NOTES,
)

SECTION_LEAVES: tuple[Leaf, ...] = register_family_leaves(
    entity="seat section",
    specs=_SECTION,
    creator=seating.create_section,
    lister=seating.list_sections,
    getter=seating.get_section,
    updater=seating.update_section,
    set_active=seating.set_section_active,
    list_fields=("id", "code", "name", "venue_id", "capacity", "active"),
    add_specs=(("venue_id", "int", None),),
    add_required=("code", "name", "venue_id"),
    extra=(
        id_report_leaf(
            "availability",
            "section availability for a performance",
            seating.section_availability,
            ("section_id", "code", "capacity", "reserved", "free"),
        ),
    ),
)

_HOLD: tuple[ArgSpec, ...] = (
    ("holder", "text", None),
    ("seats", "int", None),
    NOTES,
)

HOLD_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="seat hold",
    specs=_HOLD,
    creator=seating.place_hold,
    lister=seating.list_holds,
    getter=seating.get_hold,
    updater=seating.update_hold,
    statuses=seating.HOLD_STATUSES,
    setter=seating.set_hold_status,
    list_fields=("id", "holder", "seats", "held_on", "expires_on", "status"),
    add_specs=(
        ("performance_id", "int", None),
        ("held_on", "text", None),
        ("expires_on", "text", None),
    ),
    add_required=("holder", "performance_id", "held_on"),
    extra=(
        as_of_report_leaf(
            "expiring",
            "holds past their expiry",
            seating.holds_expiring,
            ("hold_id", "section_code", "holder", "seats", "days_past_expiry"),
        ),
    ),
)
