"""Warmups: planning, settling, minutes banked."""

from __future__ import annotations

import sqlite3

from tests.conftest import act, refuses

from promptbook.productions import Production
from promptbook.rehearsals import schedule_rehearsal
from promptbook.warmups import plan_warmup, settle_warmup, warmup_summary


def test_warmup_summary(db: sqlite3.Connection, show: Production) -> None:
    morning = act(
        schedule_rehearsal,
        db,
        show.id,
        rehearsal_on="2027-02-27",
        starts_at="10:00",
        ends_at="13:00",
        called_by="director",
    )
    vocal = act(
        plan_warmup,
        db,
        morning.id,
        kind="vocal",
        led_by="voice coach",
        minutes=20,
        participants=14,
    )
    physical = act(
        plan_warmup,
        db,
        morning.id,
        kind="physical",
        led_by="movement",
        minutes=15,
        participants=14,
    )
    refuses("warmup_planned", plan_warmup, db, morning.id, kind="vocal")
    refuses("warmup_kind", plan_warmup, db, morning.id, kind="yoga")
    act(settle_warmup, db, vocal.id)
    act(settle_warmup, db, physical.id, skipped=True)
    refuses("warmup_settled", settle_warmup, db, vocal.id)
    summary = warmup_summary(db, show.id)
    assert summary["warmups"] == 2
    assert summary["done"] == 1
    assert summary["by_kind"]["vocal"] == 1
    assert summary["minutes_done"] == 20
    assert summary["done_bp"] == 5000
