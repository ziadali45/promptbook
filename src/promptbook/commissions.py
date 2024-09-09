"""Commissioned writing and its payment instalments.

A commission carries a total fee; instalments schedule
that fee in stages (signing, first draft, delivery) and
can never schedule or pay past the fee itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

COMMISSION_STATUSES = (
    "briefed",
    "drafting",
    "delivered",
    "accepted",
    "produced",
    "abandoned",
)
COMMISSION_TRANSITIONS = {
    "briefed": ("drafting", "abandoned"),
    "drafting": ("delivered", "abandoned"),
    "delivered": ("accepted", "drafting"),
    "accepted": ("produced",),
    "produced": (),
    "abandoned": ("briefed",),
}
