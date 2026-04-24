"""Royalty statements: drafting, issuing, settling."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.productions import Production
from promptbook.royalty_statements import (
    draft_royalty_statement,
    issue_royalty_statement,
    pay_royalty_statement,
    royalty_summary,
)


def test_royalty_summary(db: sqlite3.Connection, show: Production) -> None:
    march = act(
        draft_royalty_statement,
        db,
        show.id,
        period_label="2027-03",
        gross_cents=1_000_000,
        rate_bp=800,
    )
    assert march.royalty_cents == 80_000
    refuses(
        "royalty_period_exists",
        draft_royalty_statement,
        db,
        show.id,
        period_label="2027-03",
        gross_cents=5,
        rate_bp=800,
    )
    refuses(
        "royalty_rate",
        draft_royalty_statement,
        db,
        show.id,
        period_label="2027-04",
        gross_cents=5,
        rate_bp=10001,
    )
    refuses("royalty_unissued", pay_royalty_statement, db, march.id)
    act(issue_royalty_statement, db, march.id, issued_on="2027-04-05")
    refuses(
        "royalty_not_draft",
        issue_royalty_statement,
        db,
        march.id,
        issued_on="2027-04-06",
    )
    summary = royalty_summary(db, show.id)
    assert summary["owed_cents"] == 80_000
    assert summary["settled_share_bp"] == 0
    act(pay_royalty_statement, db, march.id)
    settled = royalty_summary(db, show.id)
    assert settled["settled_cents"] == 80_000
    assert settled["settled_share_bp"] == 10000
