"""Bank deposits: box-office cash reaching the bank.

Counted cash is not banked cash. Each deposit ties a
performance's takings to a bank reference so the gap
between drawer and statement is visible.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date
from promptbook.validation import clean_value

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

_MONEY = ("money_cents", (1, 2_000_000_000, True))


def record_bank_deposit(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    amount_cents: Any,
    deposited_on: str,
    reference: str = "",
    deposited_by: str = "",
    now: Stamp = None,
) -> BankDeposit:
    """Record cash banked from one performance."""
    get_performance(conn, performance_id)
    return _DEPOSITS.create(
        conn,
        {
            "performance_id": performance_id,
            "amount_cents": int(clean_value("amount_cents", amount_cents, _MONEY)),
            "deposited_on": parse_date("deposited_on", deposited_on).isoformat(),
            "reference": reference.strip(),
            "deposited_by": deposited_by.strip() or actor,
            "status": "deposited",
            "notes": "",
        },
        actor,
        now,
    )
