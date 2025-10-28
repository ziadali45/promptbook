"""Co-production agreements and settlements."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, make_production, raises_code
from promptbook.analytics_archive import coproduction_recoupment_by_production
from promptbook.coproductions import (
    CoproductionAgreement,
    agreements_by_partner,
    get_agreement,
    list_agreements,
    list_settlements,
    negotiate_agreement,
    record_settlement,
    reverse_settlement,
    set_agreement_status,
    set_settlement_status,
    settlements_by_year,
    update_agreement,
    update_settlement,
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


def test_coproduction_guards_reports_reversal(db: sqlite3.Connection) -> None:
    deal = _partner_deal(db)
    act(set_agreement_status, db, deal.id, status="signed")
    settlement = act(
        record_settlement,
        db,
        deal.id,
        settled_on="2027-04-01",
        gross_cents=2000000,
    )
    with raises_code("settlement_reverse_via_reverse"):
        act(set_settlement_status, db, settlement.id, status="reversed")
    assert agreements_by_partner(db)[0]["recouped_cents"] == 500000
    assert settlements_by_year(db)[0]["settlement_year"] == "2027"
    recoupment = coproduction_recoupment_by_production(db)
    assert recoupment[0]["recouped_bp"] == 5000
    act(update_settlement, db, settlement.id, gross_cents=2000000)
    reversed_settlement = act(reverse_settlement, db, settlement.id)
    assert not reversed_settlement.counted
    assert get_agreement(db, deal.id).recouped_cents == 0
    assert list_agreements(db, status="settling").total == 1
    renamed = act(update_agreement, db, deal.id, partner="Partner Theatre")
    assert renamed.code == "COP-HAMLET"


def test_coproduction_cli_round_trip(cli: CliRunner) -> None:
    production = cli.ok(
        "productions",
        "add",
        "--code",
        "PROD-COP",
        "--title",
        "Coproduction",
        "--playwright",
        "Cli Writer",
        "--opens-on",
        "2027-03-01",
        "--closes-on",
        "2027-03-20",
    )
    agreement = cli.ok(
        "coproduction-agreements",
        "add",
        "--code",
        "COP-CLI",
        "--production-id",
        str(production["id"]),
        "--partner",
        "Partner Theatre",
        "--share-bp",
        "2500",
        "--guarantee-cents",
        "10000.00",
    )
    cli.ok(
        "coproduction-agreements",
        "status",
        "--id",
        str(agreement["id"]),
        "--status",
        "signed",
    )
    settlement = cli.ok(
        "coproduction-settlements",
        "add",
        "--id",
        str(agreement["id"]),
        "--settled-on",
        "2027-04-01",
        "--gross-cents",
        "20000.00",
    )
    assert settlement["partner_share_cents"] == 500000
    by_partner = cli.ok("coproduction-agreements", "by-partner")
    assert by_partner["items"][0]["recouped_cents"] == 500000
    recoupment = cli.ok("analytics", "coproduction-recoupment")
    assert recoupment["items"][0]["recouped_bp"] == 5000


def test_coproduction_refusals(db: sqlite3.Connection) -> None:
    from conftest import refuses

    deal = _partner_deal(db)
    act(update_agreement, db, deal.id, share_bp=0)
    refuses("coproduction_share_required", set_agreement_status, db, deal.id, status="signed")
    act(update_agreement, db, deal.id, share_bp=2500)
    act(set_agreement_status, db, deal.id, status="signed")
    refuses("settlement_date_required", record_settlement, db, deal.id, gross_cents=1000)
    settlement = act(record_settlement, db, deal.id, settled_on="2027-04-01", gross_cents=2000000)
    refuses(
        "settlement_reverse_via_reverse",
        set_settlement_status,
        db,
        settlement.id,
        status="reversed",
    )
    act(reverse_settlement, db, settlement.id)
    refuses("settlement_not_counted", reverse_settlement, db, settlement.id)
