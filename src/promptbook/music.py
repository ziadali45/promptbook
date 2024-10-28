"""Music works and royalty-bearing usages.

Each work carries a royalty rate in basis points of the
gross taken when it is used; a usage records the gross
and the royalty it earns, computed once at record time.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import as_of_day, parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present


@dataclass(frozen=True)
class MusicWork(TimestampedRecord):
    code: str
    title: str
    composer: str
    publisher: str
    royalty_bp: int
    duration_minutes: int
    active: int
    notes: str


_WORKS = Family("music_works", MusicWork, "music_work")
_WORK_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "title": ("text", 200),
    "composer": ("text", 160),
    "publisher": ("optional_text", 160),
    "royalty_bp": ("int", (0, 10000, False)),
    "duration_minutes": ("int", (0, 10000, False)),
    "notes": ("optional_text", 500),
}
get_work = _WORKS.get
update_work = _WORKS.updater(_WORK_SPECS, unique_field="code")
list_works = _WORKS.lister("code")
set_work_active = _WORKS.active
create_work = _WORKS.creator(
    _WORK_SPECS, "code", "title", "composer",
    defaults={"royalty_bp": 0, "duration_minutes": 0},
    unique_field="code",
)
