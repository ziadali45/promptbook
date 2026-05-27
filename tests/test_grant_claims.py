"""Grant claims: evidence, overdraw guard, drawdown."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.grant_claims import (
    decide_grant_claim,
    grant_claim_summary,
    pay_grant_claim,
    submit_grant_claim,
)
from promptbook.grants import create_grant


def test_grant_claim_summary(db: sqlite3.Connection) -> None:
    youth_grant = act(
        create_grant,
        db,
        code="G-YOUTH",
        funder="Arts Council",
        restricted=True,
        purpose="youth cast",
        amount_cents="5000.00",
    )
    refuses(
        "claim_evidence",
        submit_grant_claim,
        db,
        youth_grant.id,
        claimed_on="2027-03-10",
        amount_cents=100000,
