"""Budget transfers: moving planned money between lines."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.budgets import get_line
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import parse_date


@dataclass(frozen=True)
class BudgetTransfer(TimestampedRecord):
    production_id: int
    from_line_id: int
    to_line_id: int
    amount_cents: int
    reason: str
    transferred_on: str
    approved_by: str
    notes: str


_TRANSFERS = Family("budget_transfers", BudgetTransfer, "budget_transfer")
get_transfer = _TRANSFERS.get
list_transfers = _TRANSFERS.child_lister(
    get_production, "production_id", "transferred_on"
)
