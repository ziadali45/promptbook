"""Grants and restricted funding."""

from __future__ import annotations

import sqlite3

from conftest import CliRunner, act, raises_code
from promptbook.grants import (
    create_grant,
    funding_summary,
    receive_grant,
    set_grant_status,
)


def test_grant_lifecycle(db: sqlite3.Connection) -> None:
    with raises_code("grant_purpose_required"):
        act(
            create_grant,
            db,
            code="G-1",
            funder="Arts Council",
            restricted=True,
            amount_cents="5000.00",
        )
    grant = act(
        create_grant,
        db,
        code="G-1",
        funder="Arts Council",
        restricted=True,
        purpose="youth cast",
        amount_cents="5000.00",
    )
    act(set_grant_status, db, grant.id, status="applied")
    act(set_grant_status, db, grant.id, status="awarded")
    with raises_code("grant_overreceived"):
        act(receive_grant, db, grant.id, amount_cents="5000.01")
    part = act(receive_grant, db, grant.id, amount_cents="2000.00")
    assert part.status == "receiving"
    assert part.outstanding_cents == 300000
    done = act(receive_grant, db, grant.id, amount_cents="3000.00")
    assert done.status == "closed"
    summary = funding_summary(db)
    assert summary[0]["restricted"] == 1
    assert summary[0]["received_cents"] == 500000


def test_grants_cli(cli: CliRunner) -> None:
    grant = cli.ok(
        "grants", "add", "--code", "G-2", "--funder", "City", "--amount-cents", "1000.00"
    )
    cli.ok("grants", "status", "--id", str(grant["id"]), "--status", "applied")
    cli.ok("grants", "status", "--id", str(grant["id"]), "--status", "awarded")
    received = cli.ok("grants", "receive", "--id", str(grant["id"]), "--amount-cents", "1000.00")
    assert received["status"] == "closed"
