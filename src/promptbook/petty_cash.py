"""Petty cash: small production spending with receipts.

The tin leaks through unrecorded small buys, so every
entry carries its category, who spent it, and whether
a receipt backs it. Unreceipted share is the control
number finance watches.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production

STATUSES = ("recorded", "reconciled", "queried")


@dataclass(frozen=True)
class PettyCashEntry(TimestampedRecord):
    production_id: int
    spent_on: str
    category: str
    amount_cents: int
    receipt_ref: str
    spent_by: str
    status: str
    notes: str


_ENTRIES = Family("petty_cash_entries", PettyCashEntry, "petty_cash_entry")
get_petty_cash = _ENTRIES.get
list_petty_cash = _ENTRIES.child_lister(
    get_production, "production_id", "spent_on", status_choices=STATUSES
)
