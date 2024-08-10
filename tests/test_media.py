"""Media assets and usages."""

from __future__ import annotations

import sqlite3

from conftest import act, raises_code
from promptbook.media import create_asset, list_usages, record_usage


def test_usage_after_rights_lapse_refused(db: sqlite3.Connection) -> None:
    still = act(
        create_asset,
        db,
        code="IMG-001",
        title="Opening night still",
        captured_on="2027-03-01",
        rights_until="2027-12-31",
        creator="Ana",
    )
    use = act(record_usage, db, still.id, channel="web", used_on="2027-06-01")
    assert use.channel == "web"
    with raises_code("media_rights_lapsed"):
        act(record_usage, db, still.id, channel="poster", used_on="2028-01-15")
    assert len(list_usages(db, still.id).items) == 1

