"""Record families: one table, type, and entity bound once.

Domain modules declare ``_F = Family(table, Record,
entity)`` and bind one-line wrappers instead of repeating
the same arguments in every function. The primitives live
in ``record``; this module is the ergonomic seam over
them, split out as the family surface grew.
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from promptbook.record import (
    Page,
    TimestampedRecord,
    create_record,
    filtered_page,
    get_record,
    update_record,
)
from promptbook.store import Conn, Stamp, audit_event, mutation, update_row
from promptbook.validation import FieldSpec, clean_fields, require_present

T = TypeVar("T", bound=TimestampedRecord)

__all__ = ["Family", "Page", "TimestampedRecord"]
