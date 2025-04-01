"""Surtitle scripts and their timed cues.

A script belongs to a production and a language; cues
are numbered lines an operator advances during the show.
Publishing a script recounts its cues and refuses an
empty script, so the count operators trust is measured.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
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
