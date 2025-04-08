"""CLI leaves for surtitle scripts and cues."""

from __future__ import annotations

from promptbook import surtitles
from promptbook.cli_register import child_leaves, stateful_leaves
from promptbook.cli_report_leaves import plain_report_leaf
from promptbook.cli_specs import CODE, NOTES, ArgSpec, Leaf

_SCRIPT: tuple[ArgSpec, ...] = (
    CODE,
    ("language", "text", None),
    ("title", "text", None),
    ("translator", "text", None),
    NOTES,
)

SCRIPT_LEAVES: tuple[Leaf, ...] = stateful_leaves(
    entity="surtitle script",
    specs=_SCRIPT,
    creator=surtitles.draft_script,
    lister=surtitles.list_scripts,
    getter=surtitles.get_script,
    updater=surtitles.update_script,
    statuses=surtitles.SCRIPT_STATUSES,
    setter=surtitles.set_script_status,
    list_fields=("id", "code", "language", "title", "cue_count", "status"),
    add_specs=(("production_id", "int", None),),
    add_required=("code", "language", "title", "production_id"),
    extra=(
        plain_report_leaf(
            "by-language",
            "surtitle scripts grouped by language",
            surtitles.scripts_by_language,
            ("language", "scripts", "ready_scripts", "cues"),
        ),
    ),
)


_CUE: tuple[ArgSpec, ...] = (
    ("cue_number", "int", None),
    ("starts_at", "text", None),
    ("speaker", "text", None),
    ("line_text", "text", None),
    NOTES,
)

CUE_LEAVES: tuple[Leaf, ...] = child_leaves(
    entity="surtitle cue",
    specs=_CUE,
    creator=surtitles.add_cue,
    lister=surtitles.list_cues,
    getter=surtitles.get_cue,
    updater=surtitles.update_cue,
    statuses=surtitles.CUE_STATUSES,
    setter=surtitles.set_cue_status,
    list_fields=("id", "cue_number", "starts_at", "speaker", "status"),
    add_required=("cue_number", "line_text"),
    extra=(
        plain_report_leaf(
            "by-speaker",
            "surtitle cues grouped by speaker",
            surtitles.cues_by_speaker,
            ("speaker", "cues", "checked_cues", "scripts"),
        ),
    ),
)
