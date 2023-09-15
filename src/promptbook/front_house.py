"""Front of house: ushers, incidents, lost property, merchandise.

Merchandise sales draw stock down in the same transaction
that records the sale, and a sale that would take stock
below zero is refused rather than clamped.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.people import get_person
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date, parse_time
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

USHER_ROLES = ("usher", "door", "box_office", "cloakroom", "lead")
SHIFT_STATUSES = ("scheduled", "confirmed", "worked", "no_show", "cancelled")
SHIFT_TRANSITIONS = {
    "scheduled": ("confirmed", "cancelled"),
    "confirmed": ("worked", "no_show", "cancelled"),
    "worked": (),
    "no_show": (),
    "cancelled": (),
}
