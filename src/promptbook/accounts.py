"""Chart of accounts: the ledger's named buckets."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.family import Family, TimestampedRecord
from promptbook.reporting import grouped_count
from promptbook.store import Conn
from promptbook.validation import FieldSpec

KINDS = ("asset", "liability", "equity", "income", "expense")


@dataclass(frozen=True)
class Account(TimestampedRecord):
    code: str
    name: str
    kind: str
    notes: str
    active: int


_ACCOUNTS = Family("accounts", Account, "account")
_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "kind": ("choice", KINDS),
    "notes": ("optional_text", 500),
}

create_account = _ACCOUNTS.creator(
    _SPECS, "code", "name", defaults={"kind": "expense"}, unique_field="code"
)
get_account = _ACCOUNTS.get
list_accounts = _ACCOUNTS.lister("code", "kind", KINDS)
update_account = _ACCOUNTS.updater(_SPECS, unique_field="code")
set_account_active = _ACCOUNTS.active


def kind_summary(conn: Conn) -> list[dict[str, object]]:
    return grouped_count(conn, "accounts", "kind", "accounts")
