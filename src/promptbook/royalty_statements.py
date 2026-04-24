"""Royalty statements: what the rights holder is owed.

Each statement freezes a period's gross and rate so the
royalty due can be audited long after ticket prices move;
issuing and paying are separate, guarded steps.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date

ROYALTY_STATUSES = ("draft", "issued", "paid")


@dataclass(frozen=True)
class RoyaltyStatement(TimestampedRecord):
    production_id: int
    period_label: str
    gross_cents: int
    rate_bp: int
    royalty_cents: int
    issued_on: str | None
    status: str
    notes: str


_STATEMENTS = Family("royalty_statements", RoyaltyStatement, "royalty_statement")
get_royalty_statement = _STATEMENTS.get
list_royalty_statements = _STATEMENTS.child_lister(
    get_production, "production_id", "period_label", status_choices=ROYALTY_STATUSES
)


def draft_royalty_statement(
    conn: Conn,
    production_id: int,
    *,
    actor: str,
    period_label: str,
    gross_cents: int,
    rate_bp: int,
    now: Stamp = None,
) -> RoyaltyStatement:
    """Draft a statement; royalty is gross times rate, floored."""
    production = get_production(conn, production_id)
    if not period_label.strip():
        raise validation("royalty_period", "period label is required")
    if gross_cents < 0:
        raise validation("royalty_gross", "gross cannot be negative")
    if not 0 <= rate_bp <= 10000:
        raise validation("royalty_rate", "rate must be 0..10000 bp")
    duplicate = query_dicts(
        conn,
        "SELECT id FROM royalty_statements WHERE production_id = ?"
        " AND period_label = ?",
        (production.id, period_label.strip()),
    )
    if duplicate:
        raise conflict("royalty_period_exists", "period already has a statement")
    return _STATEMENTS.create(
        conn,
        {
            "production_id": production.id,
            "period_label": period_label.strip(),
            "gross_cents": gross_cents,
            "rate_bp": rate_bp,
            "royalty_cents": gross_cents * rate_bp // 10000,
            "status": "draft",
        },
        actor,
        now,
    )


def issue_royalty_statement(
    conn: Conn,
    statement_id: int,
    *,
    actor: str,
    issued_on: str,
    now: Stamp = None,
) -> RoyaltyStatement:
    """Issue a drafted statement to the rights holder."""
    statement = get_royalty_statement(conn, statement_id)
    if statement.status != "draft":
        raise conflict("royalty_not_draft", "only drafts can be issued")
    return _STATEMENTS.update(
        conn,
        statement_id,
        {
            "status": "issued",
            "issued_on": parse_date("issued_on", issued_on).isoformat(),
        },
        actor,
        now,
    )


def pay_royalty_statement(
    conn: Conn, statement_id: int, *, actor: str, now: Stamp = None
) -> RoyaltyStatement:
    """Mark an issued royalty statement as paid."""
    statement = get_royalty_statement(conn, statement_id)
    if statement.status != "issued":
        raise conflict("royalty_unissued", "only issued statements can be paid")
    return _STATEMENTS.update(conn, statement_id, {"status": "paid"}, actor, now)


def royalty_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Royalties drafted, issued, and paid for a production."""
    royalty_rows = query_dicts(
        conn,
        "SELECT status, gross_cents, royalty_cents FROM royalty_statements"
        " WHERE production_id = ?",
        (production_id,),
    )
    owed = sum(
        int(row["royalty_cents"])
        for row in royalty_rows
        if row["status"] == "issued"
    )
    settled = sum(
        int(row["royalty_cents"]) for row in royalty_rows if row["status"] == "paid"
    )
    return {
        "production_id": production_id,
        "statements": len(royalty_rows),
        "gross_cents": sum(int(row["gross_cents"]) for row in royalty_rows),
        "owed_cents": owed,
        "settled_cents": settled,
        "settled_share_bp": share_bp(settled, owed + settled),
    }
