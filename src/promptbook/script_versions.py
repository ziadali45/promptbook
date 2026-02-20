"""Script versions: which draft the company is rehearsing.

Cuts and rewrites change running time and cues; the
register records each issued version so nobody works
from a superseded draft by accident.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production

STATUSES = ("issued", "superseded", "locked")


@dataclass(frozen=True)
class ScriptVersion(TimestampedRecord):
    production_id: int
    version_label: str
    issued_on: str
    page_count: int
    change_summary: str
    status: str
    notes: str


_VERSIONS = Family("script_versions", ScriptVersion, "script_version")
get_script_version = _VERSIONS.get
list_script_versions = _VERSIONS.child_lister(
    get_production, "production_id", "issued_on", status_choices=STATUSES
)
