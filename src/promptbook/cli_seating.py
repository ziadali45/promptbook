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
