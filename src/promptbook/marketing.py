"""Marketing: campaigns, press, and assets.

Spend is refused outside the campaign window and beyond
its budget, so the channel report can be trusted against
the money actually authorised.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date, parse_window
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

CAMPAIGN_STATUSES = ("planned", "live", "paused", "ended", "cancelled")
CAMPAIGN_TRANSITIONS = {
    "planned": ("live", "cancelled"),
    "live": ("paused", "ended"),
    "paused": ("live", "ended"),
    "ended": (),
    "cancelled": (),
}
CHANNELS = ("print", "social", "search", "radio", "outdoor", "email", "partner")


@dataclass(frozen=True)
class Campaign(TimestampedRecord):
    production_id: int | None
    code: str
    name: str
    status: str
    starts_on: str
    ends_on: str
    budget_cents: int
    notes: str


_CAMPAIGNS = Family("campaigns", Campaign, "campaign")
_CAMPAIGN_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "budget_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_campaign = _CAMPAIGNS.get
update_campaign = _CAMPAIGNS.updater(_CAMPAIGN_SPECS, unique_field="code")
list_campaigns = _CAMPAIGNS.lister(
    "starts_on", choices={"status": CAMPAIGN_STATUSES}, active=False
)
set_campaign_status = status_setter(
    "campaigns",
    "campaign",
    get_campaign,
    CAMPAIGN_STATUSES,
    CAMPAIGN_TRANSITIONS,
)
