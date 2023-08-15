"""Audience: patrons, memberships, group and access bookings.

Consent is explicit per channel and defaults to no: a
patron only appears on a mailing export for a channel
they opted into, and withdrawing consent is an ordinary
update that takes effect immediately.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date, parse_window
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

PATRON_KINDS = ("individual", "member", "educator", "press", "sponsor")


@dataclass(frozen=True)
class Patron(TimestampedRecord):
    code: str
    name: str
    email: str
    phone: str
    kind: str
    consent_email: int
    consent_post: int
    notes: str
    active: int
