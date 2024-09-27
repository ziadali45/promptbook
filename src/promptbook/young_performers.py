"""Young performer licences and chaperone shifts.

A young performer may only be rostered while a granted
licence covers the shift date, with a named chaperone,
and never past the licence's weekly hours cap.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

LICENCE_STATUSES = ("applied", "granted", "suspended", "expired", "withdrawn")
LICENCE_TRANSITIONS = {
    "applied": ("granted", "withdrawn"),
    "granted": ("suspended", "expired"),
    "suspended": ("granted", "withdrawn"),
    "expired": ("applied",),
    "withdrawn": ("applied",),
}


@dataclass(frozen=True)
class YoungPerformerLicence(TimestampedRecord):
    code: str
    person_id: int
    production_id: int | None
    guardian: str
    issued_on: str | None
    expires_on: str | None
    max_hours_week: int
    status: str
    notes: str


_LICENCES = Family(
    "young_performer_licences", YoungPerformerLicence, "young_performer_licence"
)
_LICENCE_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "guardian": ("optional_text", 160),
    "max_hours_week": ("int", (1, 40, False)),
    "notes": ("optional_text", 500),
}
get_licence = _LICENCES.get
update_licence = _LICENCES.updater(_LICENCE_SPECS, unique_field="code")
list_licences = _LICENCES.lister("code", {"status": LICENCE_STATUSES}, active=False)
