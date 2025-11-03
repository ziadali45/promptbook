"""Insurance policies and claims."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.insurance import (
    create_policy,
    expiring_policies,
    list_claims,
    open_claim,
    settle_claim,
)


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
    )
    assert claim.status == "open"
    assert claim.outstanding_cents == 25_000
    assert [row.id for row in list_claims(db, policy_id).items] == [claim.id]


def test_claim_guards(db: sqlite3.Connection) -> None:
    policy_id = _policy(db)
    with raises_code("claim_outside_cover"):
        act(
            open_claim,
            db,
            policy_id,
            claimed_on="2028-02-01",
            incident_on="2028-01-15",
            amount_cents=1_000,
        )
    with raises_code("claim_exceeds_cover"):
        act(
            open_claim,
            db,
            policy_id,
            claimed_on="2027-06-10",
            incident_on="2027-06-01",
            amount_cents=2_000_000,
        )
    with raises_code("claim_before_incident"):
        act(
            open_claim,
            db,
            policy_id,
            claimed_on="2027-05-01",
            incident_on="2027-06-01",
            amount_cents=1_000,
        )


def test_settle_claim_and_expiring(db: sqlite3.Connection) -> None:
    policy_id = _policy(db)
    claim = act(
        open_claim,
        db,
        policy_id,
        claimed_on="2027-06-10",
        incident_on="2027-06-01",
        amount_cents=25_000,
    )
    with raises_code("claim_oversettled"):
        act(settle_claim, db, claim.id, settled_cents=30_000)
    settled = act(settle_claim, db, claim.id, settled_cents=20_000)
    assert settled.status == "settled"
    assert settled.outstanding_cents == 5_000
    soon = expiring_policies(db, as_of="2027-12-01", within_days=60)
    assert [row["code"] for row in soon] == ["INS-PL"]
    assert expiring_policies(db, as_of="2027-01-01", within_days=30) == []


def test_claim_settlement_refusals(db: sqlite3.Connection) -> None:
    from conftest import refuses

    policy_id = _policy(db)
    refuses(
        "claim_amount_required",
        open_claim,
        db,
        policy_id,
        claimed_on="2027-06-10",
        incident_on="2027-06-01",
        amount_cents=0,
    )
    refuses(
        "claim_before_incident",
        open_claim,
        db,
        policy_id,
        claimed_on="2027-05-01",
        incident_on="2027-06-01",
        amount_cents=1000,
    )
    claim = act(
        open_claim,
        db,
        policy_id,
        claimed_on="2027-06-10",
        incident_on="2027-06-01",
        amount_cents=5000,
    )
    refuses("claim_settlement_invalid", settle_claim, db, claim.id, settled_cents="5.00")
    refuses("claim_settlement_invalid", settle_claim, db, claim.id, settled_cents=-1)
    refuses("claim_oversettled", settle_claim, db, claim.id, settled_cents=6000)
    act(settle_claim, db, claim.id, settled_cents=5000)
    refuses("claim_not_settleable", settle_claim, db, claim.id, settled_cents=100)
    with raises_code("horizon_invalid"):
        expiring_policies(db, as_of="2027-06-01", within_days="30")
    with raises_code("horizon_invalid"):
        expiring_policies(db, as_of="2027-06-01", within_days=731)
