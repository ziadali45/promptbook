"""Gala fundraising events and auction lots.

Lots are pledged by donors, offered on the night, and sold
only through the sell action so the winning bid and the
event total move together. A bid below reserve, or a sale
without a named winner, is refused.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec
from promptbook.venues import get_venue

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
get_event = _EVENTS.get
update_event = _EVENTS.updater(_EVENT_SPECS, unique_field="code")
list_events = _EVENTS.lister(
    "event_on",
    {"status": EVENT_STATUSES},
    active=False,
)


plan_event = _EVENTS.creator(
    _EVENT_SPECS,
    "code",
    "title",
    defaults={"target_cents": 0, "raised_cents": 0, "status": "planned"},
    active=False,
    dates=("event_on",),
    required_dates=("event_on",),
    refs=(("venue_id", get_venue), ("production_id", get_production)),
    unique_field="code",
)


def _event_guard(
    conn: Conn,
    event: GalaEvent,
    target: str,
    extra: dict[str, Any],
) -> None:
    if target == "closed":
        offered = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS offered_lots FROM auction_lots
            WHERE event_id = ? AND status = 'offered'
            """,
            (event.id,),
        )
        if int(offered[0]["offered_lots"]):
            raise conflict("gala_lots_offered", "settle offered lots before closing")
    if target == "cancelled" and event.raised_cents:
        raise conflict("gala_has_sales", "a gala with sales cannot be cancelled")


set_event_status = status_setter(
    "gala_events",
    "gala_event",
    get_event,
    EVENT_STATUSES,
    EVENT_TRANSITIONS,
    guard=_event_guard,
)
