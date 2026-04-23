"""Programme prints: print run and waste."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, make_performance, refuses

from promptbook.programme_prints import programme_waste, record_programme_print


def test_programme_waste(db: sqlite3.Connection) -> None:
    print_production, print_performance = make_performance(db)
    run = act(
        record_programme_print,
        db,
        print_performance,
        printed_count=100,
        distributed_count=82,
        unit_cost_cents="0.35",
        printed_on="2027-02-28",
    )
    assert run.unit_cost_cents == 35
    summary = programme_waste(db, print_production)
    assert summary["waste"] == 18
    assert summary["waste_bp"] == 1800
    assert summary["waste_cost_cents"] == 630
    refuses(
        "programme_print_exists",
        record_programme_print,
        db,
        print_performance,
        printed_count=10,
        printed_on="2027-02-28",
    )
