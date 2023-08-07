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


_ACCOUNTS = Family("bank_accounts", BankAccount, "bank_account")
_ACCOUNT_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "bank_name": ("optional_text", 160),
    "account_ref": ("optional_text", 64),
    "kind": ("choice", ACCOUNT_KINDS),
    "opening_cents": _SIGNED,
    "notes": ("optional_text", 500),
}

create_bank_account = _ACCOUNTS.creator(
    _ACCOUNT_SPECS,
    "code",
    "name",
    defaults={"kind": "current", "opening_cents": 0},
    unique_field="code",
)
get_bank_account = _ACCOUNTS.get
list_bank_accounts = _ACCOUNTS.lister("code", "kind", ACCOUNT_KINDS)
update_bank_account = _ACCOUNTS.updater(_ACCOUNT_SPECS, unique_field="code")
set_bank_account_active = _ACCOUNTS.active


STATEMENT_STATUSES = ("open", "reconciling", "closed")
STATEMENT_TRANSITIONS = {
    "open": ("reconciling", "closed"),
    "reconciling": ("open", "closed"),
    "closed": (),
}


@dataclass(frozen=True)
class BankStatement(TimestampedRecord):
    bank_account_id: int
    period_start: str
    period_end: str
    opening_cents: int
    closing_cents: int
    status: str
    notes: str


_STATEMENTS = Family("bank_statements", BankStatement, "bank_statement")
_STATEMENT_SPECS: dict[str, FieldSpec] = {
    "opening_cents": _SIGNED,
    "closing_cents": _SIGNED,
    "notes": ("optional_text", 500),
}
get_statement = _STATEMENTS.get
update_statement = _STATEMENTS.updater(_STATEMENT_SPECS)
list_statements = _STATEMENTS.child_lister(
    get_bank_account, "bank_account_id", "period_start", status_choices=STATEMENT_STATUSES
)
