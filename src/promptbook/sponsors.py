"""Sponsors and promised benefits.

Pledges are tracked against money received, and every
promised benefit (programme credit, tickets, signage)
has a delivery state so nothing promised is forgotten.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import TimestampedRecord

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

