"""Bank deposits: box-office cash reaching the bank.

Counted cash is not banked cash. Each deposit ties a
performance's takings to a bank reference so the gap
between drawer and statement is visible.
"""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance

STATUSES = ("deposited", "cleared", "queried")


@dataclass(frozen=True)
class BankDeposit(TimestampedRecord):
    performance_id: int
    amount_cents: int
    deposited_on: str
    reference: str
    deposited_by: str
    status: str
    notes: str


_DEPOSITS = Family("bank_deposits", BankDeposit, "bank_deposit")
get_bank_deposit = _DEPOSITS.get
list_bank_deposits = _DEPOSITS.child_lister(
    get_performance, "performance_id", "deposited_on", status_choices=STATUSES
)
