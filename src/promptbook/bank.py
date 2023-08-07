"""Bank reconciliation: accounts, statements, matched lines.

A statement line carries a signed amount: money in is
positive, money out is negative. Matching ties a line to
the payment, donation, or grant tranche that explains it;
the signed amounts must agree, so an invoice payment
(money in) never matches a bill payment (money out).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, Page, TimestampedRecord
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_window
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

ACCOUNT_KINDS = ("current", "savings", "reserve", "petty_cash")
_SIGNED = ("money_cents", (-2_000_000_000, 2_000_000_000, False))


@dataclass(frozen=True)
class BankAccount(TimestampedRecord):
    code: str
    name: str
    bank_name: str
    account_ref: str
    kind: str
    opening_cents: int
    notes: str
    active: int
