"""Rehearsal warmups: vocal and physical preparation.

Warmups are led, timed, and counted per rehearsal so
skipped preparation is visible before voices are strained
in a long technical rehearsal.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import count_by, share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.rehearsals import get_rehearsal
from promptbook.store import Conn, Stamp, query_dicts

WARMUP_KINDS = ("vocal", "physical", "dance", "breath")
WARMUP_STATUSES = ("planned", "done", "skipped")


@dataclass(frozen=True)
class Warmup(TimestampedRecord):
    rehearsal_id: int
    led_by: str
    kind: str
    minutes: int
    participants: int
    status: str
    notes: str


_WARMUPS = Family("rehearsal_warmups", Warmup, "warmup")
get_warmup = _WARMUPS.get
list_warmups = _WARMUPS.child_lister(
    get_rehearsal, "rehearsal_id", "kind", status_choices=WARMUP_STATUSES
)


def plan_warmup(
    conn: Conn,
    rehearsal_id: int,
    *,
    actor: str,
    kind: str = "vocal",
    led_by: str = "",
    minutes: int = 0,
    participants: int = 0,
    now: Stamp = None,
) -> Warmup:
    """Plan one warmup inside a rehearsal."""
    rehearsal = get_rehearsal(conn, rehearsal_id)
    if kind not in WARMUP_KINDS:
        raise validation("warmup_kind", "unknown warmup kind")
    if minutes < 0 or participants < 0:
        raise validation("warmup_counts", "warmup counts cannot be negative")
    existing = query_dicts(
        conn,
        "SELECT id FROM rehearsal_warmups WHERE rehearsal_id = ?"
        " AND kind = ? AND status != 'skipped'",
        (rehearsal.id, kind),
    )
    if existing:
        raise conflict("warmup_planned", "warmup kind already planned")
    return _WARMUPS.create(
        conn,
        {
            "rehearsal_id": rehearsal.id,
            "led_by": led_by.strip(),
            "kind": kind,
            "minutes": minutes,
            "participants": participants,
            "status": "planned",
        },
        actor,
        now,
    )


def settle_warmup(
    conn: Conn,
    warmup_id: int,
    *,
    actor: str,
    skipped: bool = False,
    now: Stamp = None,
) -> Warmup:
    """Mark a warmup done, or skipped with the record kept."""
    warmup = get_warmup(conn, warmup_id)
    if warmup.status != "planned":
        raise conflict("warmup_settled", "warmup already settled")
    return _WARMUPS.update(
        conn,
        warmup_id,
        {"status": "skipped" if skipped else "done"},
        actor,
        now,
    )


def warmup_summary(conn: Conn, production_id: int) -> dict[str, Any]:
    """Warmup minutes banked across a production."""
    warmup_rows = query_dicts(
        conn,
        "SELECT w.kind, w.minutes, w.status FROM rehearsal_warmups w"
        " JOIN rehearsals r ON r.id = w.rehearsal_id"
        " WHERE r.production_id = ?",
        (production_id,),
    )
    done = [row for row in warmup_rows if row["status"] == "done"]
    return {
        "production_id": production_id,
        "warmups": len(warmup_rows),
        "done": len(done),
        "by_kind": count_by(done, "kind", WARMUP_KINDS),
        "minutes_done": sum(int(row["minutes"]) for row in done),
        "done_bp": share_bp(len(done), len(warmup_rows)),
    }
