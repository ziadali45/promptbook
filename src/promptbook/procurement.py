"""Purchase orders, lines, approval, and goods receipt.

Lines are added while an order is a draft and keep its
total current; approval needs a named approver and a
non-zero total, and receipt can never pass the quantity
ordered on a line.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.timeutil import as_of_day, parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

ORDER_STATUSES = (
    "draft",
    "approved",
    "ordered",
    "part_received",
    "received",
    "cancelled",
)
ORDER_TRANSITIONS = {
    "draft": ("approved", "cancelled"),
    "approved": ("ordered", "cancelled"),
    "ordered": ("part_received", "received", "cancelled"),
    "part_received": ("received",),
    "received": (),
    "cancelled": ("draft",),
}
