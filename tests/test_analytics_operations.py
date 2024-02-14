"""Operations analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import seed_row
from promptbook.analytics_operations import audit_by_actor


def test_audit_by_actor(db: sqlite3.Connection) -> None:
    for entity_id in (1, 2):
        seed_row(
            db,
            "audit_log",
            actor="sam",
            action="create",
            entity="production",
            entity_id=entity_id,
            created_at="2027-03-05T09:00:00+00:00",
        )
    activity = audit_by_actor(db, since="2027-03-01", until="2027-03-31")
    assert activity[0]["events"] == 2
    assert activity[0]["records_touched"] == 2
    assert activity[0]["event_share_bp"] == 10000
