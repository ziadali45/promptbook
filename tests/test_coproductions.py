"""Co-production agreements and settlements."""

from __future__ import annotations

import sqlite3

from conftest import act, make_production, raises_code
from promptbook.coproductions import (
    CoproductionAgreement,
    get_agreement,
    list_settlements,
    negotiate_agreement,
    record_settlement,
    set_agreement_status,
)


def _partner_deal(conn: sqlite3.Connection) -> CoproductionAgreement:
    hamlet = make_production(conn)
    return act(
        negotiate_agreement,
        conn,
        code="COP-HAMLET",
        production_id=hamlet.id,
        partner="Partner Theatre",
        share_bp=2500,
        guarantee_cents=1000000,
        signed_on="2027-01-15",
    )


def test_settlement_computes_partner_share(db: sqlite3.Connection) -> None:
    deal = _partner_deal(db)
    with raises_code("coproduction_not_signed"):
        act(
            record_settlement,
            db,
            deal.id,
            settled_on="2027-04-01",
            gross_cents=2000000,
        )
    act(set_agreement_status, db, deal.id, status="signed")
    settlement = act(
        record_settlement,
        db,
        deal.id,
        settled_on="2027-04-01",
        gross_cents=2000000,
    )
    assert settlement.partner_share_cents == 500000
    refreshed = get_agreement(db, deal.id)
    assert refreshed.recouped_cents == 500000
    assert refreshed.guarantee_outstanding_cents == 500000
    assert refreshed.status == "settling"
    assert list_settlements(db, deal.id, status="recorded").total == 1
