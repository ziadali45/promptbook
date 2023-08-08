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


LINE_STATUSES = ("unmatched", "matched", "ignored")
MATCH_KINDS = ("payment", "donation", "grant", "manual")


@dataclass(frozen=True)
class BankLine(TimestampedRecord):
    statement_id: int
    line_on: str
    description: str
    amount_cents: int
    reference: str
    status: str
    matched_kind: str
    matched_id: int | None
    notes: str


_LINES = Family("bank_lines", BankLine, "bank_line")
_LINE_SPECS: dict[str, FieldSpec] = {
    "description": ("text", 300),
    "amount_cents": _SIGNED,
    "reference": ("optional_text", 120),
    "notes": ("optional_text", 500),
}
get_bank_line = _LINES.get
update_bank_line = _LINES.updater(_LINE_SPECS)
list_bank_lines = _LINES.child_lister(
    get_statement, "statement_id", "line_on", status_choices=LINE_STATUSES
)


def create_bank_line(
    conn: Conn,
    statement_id: int,
    *,
    actor: str,
    line_on: str,
    now: Stamp = None,
    **values: Any,
) -> BankLine:
    statement = get_statement(conn, statement_id)
    if statement.status == "closed":
        raise conflict("statement_closed", "a closed statement takes no new lines")
    day = parse_date("line_on", line_on).isoformat()
    if not statement.period_start <= day <= statement.period_end:
        raise conflict("bank_line_outside_period", "line date falls outside the statement")
    cleaned = clean_fields(values, _LINE_SPECS, partial=False)
    require_present(cleaned, "bank_line", "description")
    if not cleaned.get("amount_cents"):
        raise conflict("bank_line_amount_required", "a bank line needs a signed amount")
    row = {
        **cleaned,
        "statement_id": statement_id,
        "line_on": day,
        "status": "unmatched",
        "matched_kind": "",
        "matched_id": None,
    }
    return _LINES.create(conn, row, actor, now)


def _expected_cents(conn: Conn, kind: str, matched_id: int) -> int:
    """Signed amount a match target explains on a statement."""
    if kind == "payment":
        row = conn.execute(
            "SELECT kind, amount_cents FROM payments WHERE id = ?", (matched_id,)
        ).fetchone()
        if row is None:
            raise conflict("bank_match_not_found", "no such payment to match")
        return int(row[1]) if row[0] == "invoice" else -int(row[1])
    if kind == "donation":
        row = conn.execute(
            "SELECT amount_cents, status FROM donations WHERE id = ?", (matched_id,)
        ).fetchone()
        if row is None or row[1] != "received":
            raise conflict("bank_match_not_found", "no received donation to match")
        return int(row[0])
    row = conn.execute(
        "SELECT received_cents FROM grants WHERE id = ?", (matched_id,)
    ).fetchone()
    if row is None or not row[0]:
        raise conflict("bank_match_not_found", "no received grant money to match")
    return int(row[0])


def match_bank_line(
    conn: Conn,
    line_id: int,
    *,
    actor: str,
    matched_kind: str,
    matched_id: int | None = None,
    now: Stamp = None,
) -> BankLine:
    if matched_kind not in MATCH_KINDS:
        raise conflict("bank_match_kind_invalid", f"kind must be one of {MATCH_KINDS}")
    with mutation(conn, actor, now) as (_actor, stamp):
        line = get_bank_line(conn, line_id)
        if line.status == "matched":
            raise conflict("bank_line_matched", "line is already matched; unmatch it first")
        if matched_kind == "manual":
            if matched_id is not None:
                raise conflict("bank_match_manual_id", "a manual match names no record")
        else:
            if matched_id is None:
                raise conflict("bank_match_id_required", "name the record being matched")
            if _expected_cents(conn, matched_kind, matched_id) != line.amount_cents:
                raise conflict("bank_match_amount", "amounts do not agree to the cent")
            taken = conn.execute(
                "SELECT id FROM bank_lines WHERE matched_kind = ?"
                " AND matched_id = ? AND status = 'matched'",
                (matched_kind, matched_id),
            ).fetchone()
            if taken is not None:
                raise conflict("bank_match_taken", "that record already explains a line")
        update_row(
            conn,
            "bank_lines",
            line_id,
            {
                "status": "matched",
                "matched_kind": matched_kind,
                "matched_id": matched_id,
                "updated_at": stamp,
            },
        )
    return get_bank_line(conn, line_id)


def set_bank_line_status(
    conn: Conn, line_id: int, *, actor: str, status: str, now: Stamp = None
) -> BankLine:
    """Unmatch or ignore a line; matching goes through match."""
    if status not in ("unmatched", "ignored"):
        raise conflict("bank_line_status_invalid", "use match to mark a line matched")
    with mutation(conn, actor, now) as (_actor, stamp):
        line = get_bank_line(conn, line_id)
        if get_statement(conn, line.statement_id).status == "closed":
            raise conflict("statement_closed", "a closed statement is frozen")
        update_row(
            conn,
            "bank_lines",
            line_id,
            {"status": status, "matched_kind": "", "matched_id": None, "updated_at": stamp},
        )
    return get_bank_line(conn, line_id)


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


def _close_guard(
    conn: Conn, statement: BankStatement, target: str, _extra: dict[str, Any]
) -> None:
    if target != "closed":
        return
    summary = statement_summary(conn, statement.id)
    if summary["unmatched_lines"]:
        raise conflict("statement_unmatched", "unmatched lines remain on the statement")
    if summary["difference_cents"]:
        raise conflict(
            "statement_difference", "closing balance does not follow from the lines"
        )


set_statement_status = status_setter(
    "bank_statements",
    "bank_statement",
    get_statement,
    STATEMENT_STATUSES,
    STATEMENT_TRANSITIONS,
    guard=_close_guard,
)


def unmatched_lines(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Unmatched lines aged against a date, oldest first."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT l.id AS line_id, l.line_on, l.description,
               l.amount_cents, a.code AS account_code,
               CAST(julianday(?) - julianday(l.line_on) AS INTEGER)
                   AS days_waiting
        FROM bank_lines l
        JOIN bank_statements s ON s.id = l.statement_id
        JOIN bank_accounts a ON a.id = s.bank_account_id
        WHERE l.status = 'unmatched'
        ORDER BY l.line_on, l.id
        """,
        (day,),
    )
