"""Technical CLI leaves."""

from __future__ import annotations

from promptbook import technical
from promptbook.cli_core import ArgSpec, Leaf
from promptbook.cli_register import (
    CODE,
    NAME,
    NOTES,
    child_leaves,
    id_report_leaf,
    plain_report_leaf,
    register_family_leaves,
    stateful_leaves,
    window_report_leaf,
)

_SET: tuple[ArgSpec, ...] = (CODE, NAME, ("location", "text", None), NOTES)

SET_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="set piece",
    specs=_SET,
    creator=technical.create_set_piece,
    lister=technical.list_set_pieces,
    getter=technical.get_set_piece,
    updater=technical.update_set_piece,
    statuses=technical.SET_STATUSES,
    setter=technical.set_set_piece_status,
    list_fields=("id", "code", "name", "status", "location"),
    add_required=("code", "name"),
)

_CUE: tuple[ArgSpec, ...] = (
    ("kind", "choice", technical.CUE_KINDS),
    ("number", "text", None),
    ("description", "text", None),
    ("standby_at", "text", None),
    NOTES,
)
