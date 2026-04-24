"""Royalty statements: what the rights holder is owed.

Each statement freezes a period's gross and rate so the
royalty due can be audited long after ticket prices move;
issuing and paying are separate, guarded steps.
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

ROYALTY_STATUSES = ("draft", "issued", "paid")


@dataclass(frozen=True)
class RoyaltyStatement(TimestampedRecord):
    production_id: int
    period_label: str
    gross_cents: int
    rate_bp: int
    royalty_cents: int
    issued_on: str | None
    status: str
    notes: str


_STATEMENTS = Family("royalty_statements", RoyaltyStatement, "royalty_statement")
get_royalty_statement = _STATEMENTS.get
list_royalty_statements = _STATEMENTS.child_lister(
    get_production, "production_id", "period_label", status_choices=ROYALTY_STATUSES
