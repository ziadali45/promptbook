"""Surtitle scripts and cues."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.surtitles import (
    SurtitleScript,
    add_cue,
    draft_script,
    list_cues,
    list_scripts,
    set_cue_status,
    set_script_status,
)


def _french_script(conn: sqlite3.Connection) -> SurtitleScript:
    hamlet = make_production(conn)
    return act(
        draft_script,
        conn,
        code="SUR-FR",
        production_id=hamlet.id,
        language="French",
        title="Hamlet surtitles",
        translator="Claire Traductrice",
    )


def test_script_readiness_counts_cues(db: sqlite3.Connection) -> None:
    french = _french_script(db)
    assert french.empty
    with raises_code("surtitle_script_empty"):
        act(set_script_status, db, french.id, status="ready")
    first_cue = act(
        add_cue,
        db,
        french.id,
        cue_number=1,
        speaker="Hamlet",
        line_text="To be, or not to be",
        starts_at="00:12:00",
    )
    act(add_cue, db, french.id, cue_number=2, speaker="Ophelia", line_text="My lord")
    with raises_code("surtitle_cue_exists"):
        act(add_cue, db, french.id, cue_number=1, line_text="Duplicate")
    act(set_cue_status, db, first_cue.id, status="checked")
    ready = act(set_script_status, db, french.id, status="ready")
    assert ready.cue_count == 2
    assert list_cues(db, french.id).total == 2
    assert list_scripts(db, status="ready").total == 1
