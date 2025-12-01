"""House reports: filing guards and curtain delays."""

from __future__ import annotations

import sqlite3

from conftest import act, make_performance, refuses
from promptbook.house_reports import (
    curtain_delay_summary,
    file_house_report,
    list_house_reports,
)


def test_file_house_report(db: sqlite3.Connection) -> None:
    production_id, performance_id = make_performance(db)
    report = act(
        file_house_report,
        db,
        performance_id,
        house_count=8,
        reported_on="2027-03-01",
        curtain_delay_minutes=5,
        incidents="Latecomers held",
    )
    assert report.status == "filed"
    assert report.reported_by == "sam"
    assert list_house_reports(db, performance_id).total == 1
    summary = curtain_delay_summary(db, production_id)
    assert summary["reports"] == 1
    assert summary["late_curtains"] == 1
    assert summary["worst_delay_minutes"] == 5
    assert summary["total_house"] == 8

