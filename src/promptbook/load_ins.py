"""Production load-ins: getting the show into the building.

Crew and truck counts are planned per venue date; a
load-in cannot complete before it has arrived, and the
summary totals the labour a production has committed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.venues import get_venue

LOAD_IN_STATUSES = ("planned", "arrived", "complete", "cancelled")


@dataclass(frozen=True)
class LoadIn(TimestampedRecord):
    production_id: int
    venue_id: int
    load_in_on: str
    crew_size: int
    truck_count: int
    status: str
    notes: str


_LOAD_INS = Family("production_load_ins", LoadIn, "load_in")
get_load_in = _LOAD_INS.get
