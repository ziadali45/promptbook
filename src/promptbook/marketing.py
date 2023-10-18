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
