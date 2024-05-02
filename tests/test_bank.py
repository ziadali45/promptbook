"""Bank reconciliation."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, raises_code
from promptbook.bank import (
    create_bank_account,
    create_statement,
    list_bank_accounts,
    set_bank_account_active,
    set_statement_status,
    statement_summary,
)
from promptbook.bank_lines import (
    create_bank_line,
    match_bank_line,
    set_bank_line_status,
    unmatched_lines,
)
from promptbook.donors import create_donation, create_donor


def test_bank_account_register(db: sqlite3.Connection) -> None:
    account = act(
        create_bank_account,
        db,
        code="BANK-MAIN",
        name="Main account",
        bank_name="Example Bank",
        opening_cents="1000.00",
    )
    assert account.kind == "current"
    assert account.opening_cents == 100000
    assert list_bank_accounts(db, kind="current").total == 1
    assert list_bank_accounts(db, kind="savings").total == 0
    with raises_code("bank_account_exists"):
        act(create_bank_account, db, code="BANK-MAIN", name="Duplicate")
    act(set_bank_account_active, db, account.id, active=False)
    assert list_bank_accounts(db, active=True).total == 0


def _account(db: sqlite3.Connection) -> int:
    return act(create_bank_account, db, code="BANK-MAIN", name="Main").id


def test_statement_period_rules(db: sqlite3.Connection) -> None:
    account_id = _account(db)
    statement = act(
        create_statement,
        db,
        account_id,
        period_start="2027-03-01",
        period_end="2027-03-31",
        opening_cents="1000.00",
        closing_cents="1250.00",
    )
    with raises_code("statement_overlap"):
        act(
            create_statement,
            db,
            account_id,
            period_start="2027-03-15",
            period_end="2027-04-15",
        )
    with raises_code("bank_line_outside_period"):
        act(
            create_bank_line,
            db,
            statement.id,
            line_on="2027-04-01",
            description="Late",
            amount_cents="10.00",
        )
    with raises_code("bank_line_amount_required"):
        act(
            create_bank_line,
            db,
            statement.id,
            line_on="2027-03-02",
            description="Zero",
            amount_cents="0.00",
        )


def test_match_and_close_statement(db: sqlite3.Connection) -> None:
    donor = act(create_donor, db, name="Pat Friend")
    gift = act(create_donation, db, donor.id, donated_on="2027-03-05", amount_cents="250.00")
    statement = act(
        create_statement,
        db,
        _account(db),
        period_start="2027-03-01",
        period_end="2027-03-31",
        opening_cents="1000.00",
        closing_cents="1250.00",
    )
    line = act(
        create_bank_line,
        db,
        statement.id,
        line_on="2027-03-05",
        description="Donation",
        amount_cents="250.00",
    )
    assert unmatched_lines(db, as_of="2027-03-20")[0]["days_waiting"] == 15
    with raises_code("statement_unmatched"):
        act(set_statement_status, db, statement.id, status="closed")
    with raises_code("bank_match_manual_id"):
        act(match_bank_line, db, line.id, matched_kind="manual", matched_id=3)
    matched = act(match_bank_line, db, line.id, matched_kind="donation", matched_id=gift.id)
    assert matched.status == "matched"
    summary = statement_summary(db, statement.id)
    assert summary["difference_cents"] == 0
    assert summary["matched_lines"] == 1
    closed = act(set_statement_status, db, statement.id, status="closed")
    assert closed.status == "closed"
    with raises_code("statement_closed"):
        act(set_bank_line_status, db, line.id, status="unmatched")


def test_bank_cli(cli: CliRunner) -> None:
    account = cli.ok(
        "bank-accounts",
        "add",
        "--code",
        "BANK-MAIN",
        "--name",
        "Main",
        "--opening-cents",
        "1000.00",
    )
    statement = cli.ok(
        "bank-statements",
        "add",
        "--id",
        str(account["id"]),
        "--period-start",
        "2027-03-01",
        "--period-end",
        "2027-03-31",
        "--opening-cents",
        "1000.00",
        "--closing-cents",
        "990.00",
    )
    line = cli.ok(
        "bank-lines",
        "add",
        "--id",
        str(statement["id"]),
        "--line-on",
        "2027-03-10",
        "--description",
        "Bank fee",
        "--amount-cents",
        "-10.00",
    )
    matched = cli.ok("bank-lines", "match", "--id", str(line["id"]), "--matched-kind", "manual")
    assert matched["status"] == "matched"
    summary = cli.ok("bank-statements", "summary", "--id", str(statement["id"]))
    assert summary["difference_cents"] == 0
    closed = cli.ok("bank-statements", "status", "--id", str(statement["id"]), "--status", "closed")
    assert closed["status"] == "closed"
    assert cli.ok("bank-lines", "unmatched", "--as-of", "2027-04-01")["total"] == 0


def test_match_guards(db: sqlite3.Connection) -> None:
    account_id = _account(db)
    act(set_bank_account_active, db, account_id, active=False)
    with raises_code("bank_account_inactive"):
        act(
            create_statement,
            db,
            account_id,
            period_start="2027-03-01",
            period_end="2027-03-31",
        )
    act(set_bank_account_active, db, account_id, active=True)
    statement = act(
        create_statement,
        db,
        account_id,
        period_start="2027-03-01",
        period_end="2027-03-31",
        opening_cents="0.00",
        closing_cents="20.00",
    )
    line = act(
        create_bank_line,
        db,
        statement.id,
        line_on="2027-03-02",
        description="Fee reversal",
        amount_cents="10.00",
    )
    with raises_code("bank_match_kind_invalid"):
        act(match_bank_line, db, line.id, matched_kind="cheque")
    with raises_code("bank_match_id_required"):
        act(match_bank_line, db, line.id, matched_kind="payment")
    with raises_code("bank_match_not_found"):
        act(match_bank_line, db, line.id, matched_kind="payment", matched_id=99)
    with raises_code("bank_match_not_found"):
        act(match_bank_line, db, line.id, matched_kind="grant", matched_id=99)
    with raises_code("bank_line_status_invalid"):
        act(set_bank_line_status, db, line.id, status="matched")
    with raises_code("statement_difference"):
        act(set_bank_line_status, db, line.id, status="ignored")
        act(set_statement_status, db, statement.id, status="closed")
