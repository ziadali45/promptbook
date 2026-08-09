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
