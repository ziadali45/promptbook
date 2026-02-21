"""Script versions: which draft the company is rehearsing.

Cuts and rewrites change running time and cues; the
register records each issued version so nobody works
from a superseded draft by accident.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation
from promptbook.timeutil import parse_date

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


def issue_script_version(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    version_label: str,
    issued_on: str,
    page_count: int = 0,
    change_summary: str = "",
    now: Stamp = None,
) -> ScriptVersion:
    """Issue a new draft, superseding the previous issued one."""
    get_production(conn, production_id)
    if not version_label.strip():
        raise validation("script_version_label", "version label must not be empty")
    if page_count < 0:
        raise conflict("script_pages_negative", "page count cannot be negative")
    with mutation(conn, actor, now):
        conn.execute(
            """
            UPDATE script_versions SET status = 'superseded'
            WHERE production_id = ? AND status = 'issued'
            """,
            (production_id,),
        )
        return _VERSIONS.create(
            conn,
            {
                "production_id": production_id,
                "version_label": version_label.strip(),
                "issued_on": parse_date("issued_on", issued_on).isoformat(),
                "page_count": page_count,
                "change_summary": change_summary.strip(),
                "status": "issued",
                "notes": "",
            },
            actor,
            now,
        )
