"""Bank statement lines: entry, matching, and ageing.

A line carries a signed amount: money in is positive,
money out is negative. Matching ties a line to the
payment, donation, or grant tranche that explains it;
the signed amounts must agree to the cent.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.bank import SIGNED_CENTS, get_statement
from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.validation import FieldSpec, clean_fields, require_present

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
    "amount_cents": SIGNED_CENTS,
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
    row = conn.execute("SELECT received_cents FROM grants WHERE id = ?", (matched_id,)).fetchone()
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
