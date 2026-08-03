"""Ticket seat upgrades: better seats, fee recorded.

An upgrade names both sections and its fee; reversing it
keeps the record so box office takings reconcile against
the fees actually charged.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_status, share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.ticketing import get_sale
from promptbook.timeutil import parse_date

UPGRADE_STATUSES = ("applied", "reversed")


@dataclass(frozen=True)
class SeatUpgrade(TimestampedRecord):
    sale_id: int
    upgraded_on: str
    from_section: str
    to_section: str
    fee_cents: int
    status: str
    notes: str


_UPGRADES = Family("ticket_seat_upgrades", SeatUpgrade, "seat_upgrade")
get_seat_upgrade = _UPGRADES.get
list_seat_upgrades = _UPGRADES.child_lister(
