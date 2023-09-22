"""CLI leaves for front of house families."""

from __future__ import annotations

from promptbook import front_house
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_register import (
    child_leaves,
    plain_report_leaf,
    register_family_leaves,
    stateful_leaves,
)
from promptbook.cli_specs import CODE, NAME, NOTES, ArgSpec, Leaf, args_with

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
