"""Insurance policies and claims."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.insurance import create_policy, list_claims, open_claim


def _policy(db: sqlite3.Connection) -> int:
    policy = act(
        create_policy,
        db,
        code="INS-PL",
        insurer="StageCover",
        kind="public_liability",
        cover_cents=1_000_000,
        premium_cents=50_000,
        starts_on="2027-01-01",
        ends_on="2027-12-31",
    )
    return policy.id


def test_claim_inside_cover(db: sqlite3.Connection) -> None:
    policy_id = _policy(db)
    claim = act(
        open_claim,
        db,
        policy_id,
        claimed_on="2027-06-10",
        incident_on="2027-06-01",
        amount_cents=25_000,
