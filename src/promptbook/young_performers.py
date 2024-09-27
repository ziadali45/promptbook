"""Young performer licences and chaperone shifts.

A young performer may only be rostered while a granted
licence covers the shift date, with a named chaperone,
and never past the licence's weekly hours cap.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, mutation, query_dicts
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

LICENCE_STATUSES = ("applied", "granted", "suspended", "expired", "withdrawn")
LICENCE_TRANSITIONS = {
    "applied": ("granted", "withdrawn"),
    "granted": ("suspended", "expired"),
    "suspended": ("granted", "withdrawn"),
    "expired": ("applied",),
    "withdrawn": ("applied",),
}
