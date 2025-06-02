"""Performance scheduling depth: sheets, moves, series."""

from __future__ import annotations

import sqlite3

from conftest import make_performance
from promptbook.performances import get_performance, venue_day_sheet


def test_venue_day_sheet(db: sqlite3.Connection) -> None:
    _production_id, performance_id = make_performance(db)
    venue_id = get_performance(db, performance_id).venue_id
    sheet = venue_day_sheet(db, venue_id, on="2027-03-01")
    assert len(sheet) == 1
    assert sheet[0]["production_code"] == "PROD-HAMLET"
    assert sheet[0]["starts_at"] == "19:30"
    assert venue_day_sheet(db, venue_id, on="2027-03-02") == []
