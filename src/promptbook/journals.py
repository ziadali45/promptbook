"""Journal entries: balanced double-entry postings."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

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
