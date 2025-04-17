"""Surtitle scripts and their timed cues.

A script belongs to a production and a language; cues
are numbered lines an operator advances during the show.
Publishing a script recounts its cues and refuses an
empty script, so the count operators trust is measured.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

SCRIPT_STATUSES = ("draft", "ready", "in_use", "archived")
SCRIPT_TRANSITIONS = {
    "draft": ("ready", "archived"),
    "ready": ("in_use", "draft", "archived"),
    "in_use": ("ready", "archived"),
    "archived": ("draft",),
}


@dataclass(frozen=True)
class SurtitleScript(TimestampedRecord):
    code: str
    production_id: int
    language: str
    title: str
    translator: str
    cue_count: int
    status: str
    notes: str

    @property
    def empty(self) -> bool:
        return self.cue_count == 0


_SCRIPTS = Family("surtitle_scripts", SurtitleScript, "surtitle_script")
_SCRIPT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "language": ("text", 60),
    "title": ("text", 200),
    "translator": ("optional_text", 160),
    "notes": ("optional_text", 500),
}
get_script = _SCRIPTS.get
update_script = _SCRIPTS.updater(_SCRIPT_SPECS, unique_field="code")
list_scripts = _SCRIPTS.lister("code", {"status": SCRIPT_STATUSES}, active=False)

draft_script = _SCRIPTS.creator(
    _SCRIPT_SPECS,
    "code",
    "language",
    "title",
    defaults={"cue_count": 0, "status": "draft"},
    active=False,
    refs=(("production_id", get_production),),
    required_refs=("production_id",),
    unique_field="code",
)


def _script_guard(conn: Conn, script: SurtitleScript, target: str, extra: dict[str, Any]) -> None:
    if target == "ready":
        counted = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS cue_rows FROM surtitle_cues
            WHERE script_id = ? AND status != 'cut'
            """,
            (script.id,),
        )
        if not int(counted[0]["cue_rows"]):
            raise conflict("surtitle_script_empty", "add cues before marking ready")
        extra["cue_count"] = int(counted[0]["cue_rows"])


set_script_status = status_setter(
    "surtitle_scripts",
    "surtitle_script",
    get_script,
    SCRIPT_STATUSES,
    SCRIPT_TRANSITIONS,
    guard=_script_guard,
)


CUE_STATUSES = ("draft", "checked", "cut")
CUE_TRANSITIONS = {
    "draft": ("checked", "cut"),
    "checked": ("draft", "cut"),
    "cut": ("draft",),
}


@dataclass(frozen=True)
class SurtitleCue(TimestampedRecord):
    script_id: int
    cue_number: int
    starts_at: str
    speaker: str
    line_text: str
    status: str
    notes: str

    @property
    def live(self) -> bool:
        return self.status != "cut"


_CUES = Family("surtitle_cues", SurtitleCue, "surtitle_cue")
_CUE_SPECS: dict[str, FieldSpec] = {
    "cue_number": ("int", (1, 100000, True)),
    "starts_at": ("optional_text", 20),
    "speaker": ("optional_text", 120),
    "line_text": ("text", 500),
    "notes": ("optional_text", 500),
}
get_cue = _CUES.get
update_cue = _CUES.updater(_CUE_SPECS)
list_cues = _CUES.child_lister(get_script, "script_id", "cue_number", CUE_STATUSES)


def _cue_parent_guard(script: SurtitleScript) -> None:
    if script.status == "archived":
        raise conflict("surtitle_script_archived", "archived scripts take no cues")


add_cue = _CUES.child_creator(
    get_script,
    "script_id",
    _CUE_SPECS,
    "cue_number",
    "line_text",
    defaults={"status": "draft"},
    parent_guard=_cue_parent_guard,
    unique_field="cue_number",
    unique_scope_fields=("script_id",),
)


def _cue_guard(conn: Conn, cue: SurtitleCue, target: str, extra: dict[str, Any]) -> None:
    if target == "checked" and not cue.line_text.strip():
        raise conflict("surtitle_cue_blank", "a checked cue needs text")


set_cue_status = status_setter(
    "surtitle_cues",
    "surtitle_cue",
    get_cue,
    CUE_STATUSES,
    CUE_TRANSITIONS,
    guard=_cue_guard,
)


def scripts_by_language(conn: Conn) -> list[dict[str, Any]]:
    """Surtitle scripts and cue totals grouped by language."""
    return query_dicts(
        conn,
        """
        SELECT language, COUNT(*) AS scripts,
               SUM(status IN ('ready', 'in_use')) AS ready_scripts,
               SUM(cue_count) AS cues
        FROM surtitle_scripts
        WHERE status != 'archived'
        GROUP BY language
        ORDER BY scripts DESC, language
        """,
    )


def cues_by_speaker(conn: Conn) -> list[dict[str, Any]]:
    """Live surtitle cues grouped by speaker."""
    return query_dicts(
        conn,
        """
        SELECT COALESCE(NULLIF(speaker, ''), 'unattributed') AS speaker,
               COUNT(*) AS cues,
               SUM(status = 'checked') AS checked_cues,
               COUNT(DISTINCT script_id) AS scripts
        FROM surtitle_cues
        WHERE status != 'cut'
        GROUP BY speaker
        ORDER BY cues DESC, speaker
        """,
    )
