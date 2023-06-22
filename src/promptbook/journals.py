"""Journal entries: balanced double-entry postings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import validation
from promptbook.family import Family, Page, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date
from promptbook.validation import FieldSpec, clean_fields

STATUSES = ("draft", "posted", "reversed")
TRANSITIONS = {
    "draft": ("posted",),
    "posted": ("reversed",),
    "reversed": (),
}


@dataclass(frozen=True)
class JournalEntry(TimestampedRecord):
    entry_on: str
    memo: str
    production_id: int | None
    status: str
    reversal_of: int | None
    notes: str


_ENTRIES = Family("journal_entries", JournalEntry, "journal_entry")
_SPECS: dict[str, FieldSpec] = {
    "memo": ("optional_text", 300),
    "notes": ("optional_text", 500),
}

get_entry = _ENTRIES.get
update_entry = _ENTRIES.updater(_SPECS)


def create_entry(
    conn: Conn,
    *,
    actor: str,
    entry_on: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> JournalEntry:
    if production_id is not None:
        get_production(conn, production_id)
    cleaned = clean_fields(values, _SPECS, partial=False)
    row = {
        **cleaned,
        "entry_on": parse_date("entry_on", entry_on).isoformat(),
        "production_id": production_id,
        "status": "draft",
        "reversal_of": None,
    }
    return _ENTRIES.create(conn, row, actor, now)


def list_entries(
    conn: Conn,
    *,
    status: str | None = None,
    production_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> Page[JournalEntry]:
    if status is not None and status not in STATUSES:
        raise validation("status_invalid", f"status must be one of {STATUSES}")
    return _ENTRIES.page(
        conn,
        "entry_on",
        limit,
        offset,
        equals={"status": status, "production_id": production_id},
    )
