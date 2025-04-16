"""Surtitle scripts and cues."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_production, raises_code
from promptbook.analytics_season import surtitle_coverage_by_production
from promptbook.surtitles import (
    SurtitleScript,
    add_cue,
    cues_by_speaker,
    draft_script,
    get_script,
    list_cues,
    list_scripts,
    scripts_by_language,
    set_cue_status,
    set_script_status,
    update_cue,
    update_script,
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


def test_surtitle_reports_and_archive_guard(db: sqlite3.Connection) -> None:
    french = _french_script(db)
    cue = act(add_cue, db, french.id, cue_number=1, speaker="Hamlet", line_text="To be")
    act(set_script_status, db, french.id, status="ready")
    language_rows = scripts_by_language(db)
    assert language_rows[0]["language"] == "French"
    assert language_rows[0]["cues"] == 1
    speaker_rows = cues_by_speaker(db)
    assert speaker_rows[0]["speaker"] == "Hamlet"
    coverage = surtitle_coverage_by_production(db)
    assert coverage[0]["ready_bp"] == 10000
    renamed = act(update_script, db, french.id, title="Hamlet surtitles")
    assert renamed.code == "SUR-FR"
    edited = act(update_cue, db, cue.id, line_text="To be, or not to be")
    assert edited.live
    assert get_script(db, french.id).cue_count == 1
    act(set_script_status, db, french.id, status="archived")
    with raises_code("surtitle_script_archived"):
        act(add_cue, db, french.id, cue_number=2, line_text="Too late")


def test_surtitle_cli_round_trip(cli: CliRunner) -> None:
    production = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-SUR",
        "--title",
        "Surtitle Production",
        "--playwright",
        "Cli Writer",
        "--opens-on",
        "2027-03-01",
        "--closes-on",
        "2027-03-20",
    )
    script = cli.ok(
        "surtitle-scripts",
        "add",
        "--code",
        "SUR-CLI",
        "--production-id",
        str(production["id"]),
        "--language",
        "French",
        "--title",
        "Cli surtitles",
    )
    cue = cli.ok(
        "surtitle-cues",
        "add",
        "--id",
        str(script["id"]),
        "--cue-number",
        "1",
        "--speaker",
        "Hamlet",
        "--line-text",
        "To be",
    )
    cli.ok("surtitle-cues", "status", "--id", str(cue["id"]), "--status", "checked")
    ready = cli.ok("surtitle-scripts", "status", "--id", str(script["id"]), "--status", "ready")
    assert ready["cue_count"] == 1
    by_language = cli.ok("surtitle-scripts", "by-language")
    assert by_language["items"][0]["language"] == "French"
    by_speaker = cli.ok("surtitle-cues", "by-speaker")
    assert by_speaker["items"][0]["speaker"] == "Hamlet"
    coverage = cli.ok("analytics", "surtitle-coverage")
    assert coverage["items"][0]["ready_scripts"] == 1
