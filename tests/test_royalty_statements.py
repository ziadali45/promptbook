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
