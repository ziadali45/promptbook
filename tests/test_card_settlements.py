"""Card settlements: gross, fees, net."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.card_settlements import card_fee_summary, record_card_settlement


def test_card_fee_summary(db: sqlite3.Connection) -> None:
    card_production, card_performance = make_performance(db)
    settled = act(
        record_card_settlement,
        db,
        card_performance,
        gross_cents="200.00",
        fees_cents=300,
        settled_on="2027-03-03",
        reference="STL-1",
    )
    assert settled.net_cents == 19700
    summary = card_fee_summary(db, card_production)
    assert summary["fee_bp"] == 150
    assert summary["net_cents"] == 19700
    refuses(
        "card_fees_exceed_gross",
        record_card_settlement,
        db,
        card_performance,
        gross_cents=100,
        fees_cents=101,
        settled_on="2027-03-03",
    )
