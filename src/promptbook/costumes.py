"""Costumes: garments, cleaning state, and fittings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.inventory import CONDITIONS, base_specs
from promptbook.people import get_person
from promptbook.productions import get_production
from promptbook.reporting import grouped_count
from promptbook.roles import get_role
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import apply_status, check_transition
from promptbook.validation import FieldSpec, clean_fields

CLEANING_STATES = ("clean", "needs_cleaning", "at_cleaners")
FITTING_STATUSES = ("scheduled", "fitted", "alterations", "ready", "cancelled")
FITTING_TRANSITIONS = {
    "scheduled": ("fitted", "cancelled"),
    "fitted": ("alterations", "ready", "cancelled"),
    "alterations": ("fitted", "ready", "cancelled"),
    "ready": (),
    "cancelled": (),
}


@dataclass(frozen=True)
class Costume(TimestampedRecord):
    code: str
    name: str
    size: str
    period: str
    condition: str
    cleaning_state: str
    maker: str
    location: str
    cost_cents: int | None
    notes: str
    active: int
