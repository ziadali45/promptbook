"""Sponsors and promised benefits.

Pledges are tracked against money received, and every
promised benefit (programme credit, tickets, signage)
has a delivery state so nothing promised is forgotten.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

TIERS = ("title", "presenting", "partner", "supporter")
SPONSOR_STATUSES = ("prospect", "confirmed", "active", "completed", "lapsed")
SPONSOR_TRANSITIONS = {
    "prospect": ("confirmed", "lapsed"),
    "confirmed": ("active", "lapsed"),
    "active": ("completed", "lapsed"),
    "completed": (),
    "lapsed": ("prospect",),
}
_SPONSOR_MONEY = ("money_cents", (0, 10_000_000_000, False))


@dataclass(frozen=True)
class Sponsor(TimestampedRecord):
    code: str
    name: str
    contact: str
    tier: str
    pledged_cents: int
    received_cents: int
    starts_on: str | None
    ends_on: str | None
    status: str
    notes: str

    @property
    def outstanding_cents(self) -> int:
        return self.pledged_cents - self.received_cents


_SPONSORS = Family("sponsors", Sponsor, "sponsor")
_SPONSOR_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "contact": ("optional_text", 200),
    "tier": ("choice", TIERS),
    "pledged_cents": _SPONSOR_MONEY,
    "notes": ("optional_text", 500),
}
get_sponsor = _SPONSORS.get
update_sponsor = _SPONSORS.updater(_SPONSOR_SPECS, unique_field="code")
list_sponsors = _SPONSORS.lister("code", {"status": SPONSOR_STATUSES}, active=False)
