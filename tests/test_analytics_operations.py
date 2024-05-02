"""Operations analytics reports."""

from __future__ import annotations

import sqlite3

from conftest import make_production, raises_code, seed_row
from promptbook.analytics_operations import (
    actor_role_coverage,
    audit_action_mix,
    audit_by_actor,
    audit_daily_volume,
    company_dashboard,
    stale_draft_counts,
)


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


def test_actor_role_coverage(db: sqlite3.Connection) -> None:
    seed_row(db, "actor_roles", actor="sam", role="admin", granted_by="root", active=1)
    seed_row(db, "actor_roles", actor="ada", role="admin", granted_by="root", active=1)
    coverage = actor_role_coverage(db)
    assert coverage[0]["holders"] == 2
    assert coverage[0]["holder_share_bp"] == 10000


def test_stale_draft_counts(db: sqlite3.Connection) -> None:
    seed_row(
        db,
        "invoices",
        code="INV-OLD",
        customer="School",
        issued_on="2027-01-01",
        due_on="2027-02-01",
        status="draft",
        created_at="2027-01-01T09:00:00+00:00",
        updated_at="2027-01-01T09:00:00+00:00",
    )
    report = stale_draft_counts(db, as_of="2027-03-01", stale_days=30)
    invoices = next(row for row in report if row["family"] == "invoices")
    assert invoices["stale"] == 1
    with raises_code("stale_days_invalid"):
        stale_draft_counts(db, as_of="2027-03-01", stale_days=0)


def test_company_dashboard(db: sqlite3.Connection) -> None:
    make_production(db)
    dashboard = company_dashboard(db, as_of="2027-03-01")
    assert dashboard["open_productions"] == 1
    assert dashboard["net_receivables_cents"] == 0
    assert dashboard["as_of"] == "2027-03-01"


def test_audit_action_mix(db: sqlite3.Connection) -> None:
    for action, entity_id in (("create", 1), ("create", 2), ("create", 3), ("update", 1)):
        seed_row(
            db,
            "audit_log",
            actor="sam",
            action=action,
            entity="production",
            entity_id=entity_id,
            created_at="2027-03-05T10:00:00",
        )
    mix = audit_action_mix(db, since="2027-03-01", until="2027-03-31")
    assert mix[0]["action"] == "create"
    assert mix[0]["event_share_bp"] == 7500
    assert mix[0]["records"] == 3


def test_audit_daily_volume(db: sqlite3.Connection) -> None:
    for day, entity_id in (
        ("2027-03-05", 1),
        ("2027-03-05", 2),
        ("2027-03-05", 3),
        ("2027-03-06", 4),
    ):
        seed_row(
            db,
            "audit_log",
            actor="sam",
            action="create",
            entity="production",
            entity_id=entity_id,
            created_at=f"{day}T10:00:00",
        )
    volume = audit_daily_volume(db, since="2027-03-01", until="2027-03-31")
    assert volume[0]["day"] == "2027-03-05"
    assert volume[0]["event_share_bp"] == 7500
