"""Pit musician engagements and per-performance calls.

An engagement binds a player to a production chair for a
run; each call is one played service. Settling a played
call moves its fee into the engagement paid total in the
same transaction, so the two never drift apart.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

ENGAGEMENT_STATUSES = ("offered", "confirmed", "declined", "completed", "cancelled")
ENGAGEMENT_TRANSITIONS = {
    "offered": ("confirmed", "declined", "cancelled"),
    "confirmed": ("completed", "cancelled"),
    "declined": ("offered",),
    "completed": (),
    "cancelled": ("offered",),
}


@dataclass(frozen=True)
class MusicianEngagement(TimestampedRecord):
    code: str
    person_id: int
    production_id: int
    instrument: str
    chair_number: int
    fee_cents: int
    paid_cents: int
    starts_on: str
    ends_on: str
    status: str
    notes: str

    @property
    def outstanding_cents(self) -> int:
        return max(self.fee_cents - self.paid_cents, 0)


_ENGAGEMENTS = Family("musician_engagements", MusicianEngagement, "musician_engagement")
_ENGAGEMENT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "instrument": ("text", 120),
    "chair_number": ("int", (1, 64, False)),
    "fee_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
