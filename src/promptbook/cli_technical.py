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

CUE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="cue",
    specs=_CUE,
    creator=technical.create_cue,
    lister=technical.list_cues,
    getter=technical.get_cue,
    updater=technical.update_cue,
    statuses=technical.CUE_STATUSES,
    setter=technical.set_cue_status,
    list_fields=("id", "kind", "number", "description", "status"),
    add_required=("kind", "number"),
    extra=(
        id_report_leaf(
            "sheet",
            "cue sheet",
            technical.cue_sheet,
            ("cue_id", "kind", "number", "description", "status"),
        ),
    ),
)

_REPORT: tuple[ArgSpec, ...] = (
    ("reported_by", "text", None),
    ("house_count", "int", None),
    NOTES,
)

SHOW_REPORT_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="show report",
    specs=_REPORT,
    creator=technical.create_show_report,
    lister=technical.list_show_reports,
    getter=technical.get_show_report,
    updater=technical.update_show_report,
    statuses=technical.REPORT_STATUSES,
    setter=technical.set_show_report_status,
    list_fields=("id", "reported_by", "house_count", "status"),
    add_specs=(("started_at", "text", None), ("ended_at", "text", None)),
    add_required=("reported_by",),
)
