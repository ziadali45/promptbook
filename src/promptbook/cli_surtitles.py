"""CLI leaves for surtitle scripts and cues."""

from __future__ import annotations

from promptbook import surtitles
from promptbook.cli_register import stateful_leaves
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
