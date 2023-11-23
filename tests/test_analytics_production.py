"""Production analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_production, seed_row
from promptbook.analytics_production import readiness_by_production


def test_readiness_share_and_blocked(db: sqlite3.Connection) -> None:
    production = make_production(db)
    for area, status in (("set", "ready"), ("cast", "waived"), ("props", "blocked")):
        seed_row(
            db,
            "readiness_items",
            production_id=production.id,
            area=area,
            item=f"{area} check",
            status=status,
        )
    rows = readiness_by_production(db)
    assert rows[0]["items"] == 3
    assert rows[0]["done_items"] == 2
    assert rows[0]["blocked_items"] == 1
    assert rows[0]["ready_bp"] == 6666


def test_readiness_empty_production(db: sqlite3.Connection) -> None:
    make_production(db, code="PROD-EMPTY", title="Empty")
    rows = readiness_by_production(db)
    assert rows[0]["items"] == 0
    assert rows[0]["ready_bp"] == 0
