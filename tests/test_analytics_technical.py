"""Technical analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_production, seed_row
from promptbook.analytics_technical import cue_readiness


def test_cue_readiness_by_kind(db: sqlite3.Connection) -> None:
    production = make_production(db)
    for number, status in (("LX1", "checked"), ("LX2", "checked"), ("LX3", "draft")):
        seed_row(
            db,
            "cues",
            production_id=production.id,
            kind="lighting",
            number=number,
            status=status,
        )
    seed_row(db, "cues", production_id=production.id, kind="sound", number="SQ1", status="plotted")
    rows = cue_readiness(db)
    lighting = next(row for row in rows if row["kind"] == "lighting")
    assert lighting["cues"] == 3
    assert lighting["ready_bp"] == 6666
    assert lighting["draft_cues"] == 1
