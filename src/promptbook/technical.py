"""Technical and stage management.

Cue numbers are unique per kind within a production, so
LX 12 and SQ 12 coexist while a second LX 12 is refused.
Equipment that fails a safety check leaves service until
a later check passes it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

SET_STATUSES = ("planned", "building", "ready", "in_use", "stored", "struck")
SET_TRANSITIONS = {
    "planned": ("building", "struck"),
    "building": ("ready", "struck"),
    "ready": ("in_use", "stored"),
    "in_use": ("stored", "struck"),
    "stored": ("in_use", "struck"),
    "struck": (),
}
