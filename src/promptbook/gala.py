"""Gala fundraising events and auction lots.

Lots are pledged by donors, offered on the night, and sold
only through the sell action so the winning bid and the
event total move together. A bid below reserve, or a sale
without a named winner, is refused.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.validation import FieldSpec

EVENT_STATUSES = ("planned", "open", "closed", "cancelled")
EVENT_TRANSITIONS = {
    "planned": ("open", "cancelled"),
    "open": ("closed", "cancelled"),
    "closed": (),
    "cancelled": ("planned",),
}


@dataclass(frozen=True)
class GalaEvent(TimestampedRecord):
    code: str
    title: str
    venue_id: int | None
    production_id: int | None
    event_on: str
    target_cents: int
    raised_cents: int
    status: str
    notes: str

    @property
    def remaining_cents(self) -> int:
        return max(self.target_cents - self.raised_cents, 0)


_EVENTS = Family("gala_events", GalaEvent, "gala_event")
_EVENT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "title": ("text", 200),
    "target_cents": ("money_cents", (0, 10_000_000_000, False)),
    "notes": ("optional_text", 500),
}
