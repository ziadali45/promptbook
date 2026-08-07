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
