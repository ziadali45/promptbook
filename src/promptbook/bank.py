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
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_window
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields

ACCOUNT_KINDS = ("current", "savings", "reserve", "petty_cash")
SIGNED_CENTS = ("money_cents", (-2_000_000_000, 2_000_000_000, False))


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
    "opening_cents": SIGNED_CENTS,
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
    "opening_cents": SIGNED_CENTS,
    "closing_cents": SIGNED_CENTS,
    "notes": ("optional_text", 500),
}
get_statement = _STATEMENTS.get
update_statement = _STATEMENTS.updater(_STATEMENT_SPECS)
list_statements = _STATEMENTS.child_lister(
    get_bank_account, "bank_account_id", "period_start", status_choices=STATEMENT_STATUSES
)


def create_statement(
    conn: Conn,
    bank_account_id: int,
    *,
    actor: str,
    period_start: str,
    period_end: str,
    now: Stamp = None,
    **values: Any,
) -> BankStatement:
    account = get_bank_account(conn, bank_account_id)
    if not account.active:
        raise conflict("bank_account_inactive", "an inactive account takes no statements")
    start, end = parse_window(period_start, period_end)
    overlap = conn.execute(
        """
        SELECT id FROM bank_statements
        WHERE bank_account_id = ? AND period_start <= ?
          AND period_end >= ?
        """,
        (bank_account_id, end.isoformat(), start.isoformat()),
    ).fetchone()
    if overlap is not None:
        raise conflict("statement_overlap", "statement period overlaps an existing statement")
    cleaned = clean_fields(values, _STATEMENT_SPECS, partial=False)
    row = {
        **cleaned,
        "bank_account_id": bank_account_id,
        "period_start": start.isoformat(),
        "period_end": end.isoformat(),
        "opening_cents": cleaned.get("opening_cents") or 0,
        "closing_cents": cleaned.get("closing_cents") or 0,
        "status": "open",
    }
    return _STATEMENTS.create(conn, row, actor, now)


def statement_summary(conn: Conn, statement_id: int) -> dict[str, Any]:
    """Opening, line movement, and the unexplained remainder."""
    statement = get_statement(conn, statement_id)
    rows = query_dicts(
        conn,
        """
        SELECT status, COUNT(*) AS lines,
               COALESCE(SUM(amount_cents), 0) AS total_cents
        FROM bank_lines WHERE statement_id = ?
        GROUP BY status
        """,
        (statement_id,),
    )
    by_status = {row["status"]: row for row in rows}
    movement = sum(int(row["total_cents"]) for row in rows)
    return {
        "statement_id": statement_id,
        "status": statement.status,
        "opening_cents": statement.opening_cents,
        "closing_cents": statement.closing_cents,
        "movement_cents": movement,
        "difference_cents": statement.closing_cents - statement.opening_cents - movement,
        "unmatched_lines": int(by_status.get("unmatched", {}).get("lines", 0)),
        "matched_lines": int(by_status.get("matched", {}).get("lines", 0)),
    }


def _close_guard(conn: Conn, statement: BankStatement, target: str, _extra: dict[str, Any]) -> None:
    if target != "closed":
        return
    summary = statement_summary(conn, statement.id)
    if summary["unmatched_lines"]:
        raise conflict("statement_unmatched", "unmatched lines remain on the statement")
    if summary["difference_cents"]:
        raise conflict("statement_difference", "closing balance does not follow from the lines")


set_statement_status = status_setter(
    "bank_statements",
    "bank_statement",
    get_statement,
    STATEMENT_STATUSES,
    STATEMENT_TRANSITIONS,
    guard=_close_guard,
)
