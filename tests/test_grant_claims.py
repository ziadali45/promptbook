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
    )
    first = act(
        submit_grant_claim,
        db,
        youth_grant.id,
        claimed_on="2027-03-10",
        amount_cents=200000,
        evidence_ref="invoice-bundle-1",
    )
    refuses(
        "claim_overdrawn",
        submit_grant_claim,
        db,
        youth_grant.id,
        claimed_on="2027-03-11",
        amount_cents=300001,
        evidence_ref="invoice-bundle-2",
    )
    refuses("claim_unapproved", pay_grant_claim, db, first.id)
    act(decide_grant_claim, db, first.id)
    refuses("claim_decided", decide_grant_claim, db, first.id)
    act(pay_grant_claim, db, first.id)
    summary = grant_claim_summary(db, youth_grant.id)
    assert summary["claimed_cents"] == 200000
    assert summary["paid_cents"] == 200000
    assert summary["unclaimed_cents"] == 300000
    assert summary["drawn_bp"] == 4000
