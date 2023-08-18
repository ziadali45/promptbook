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


_PATRONS = Family("patrons", Patron, "patron")
_PATRON_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "name": ("text", 160),
    "email": ("optional_text", 160),
    "phone": ("optional_text", 40),
    "kind": ("choice", PATRON_KINDS),
    "consent_email": ("flag", None),
    "consent_post": ("flag", None),
    "notes": ("optional_text", 500),
}

create_patron = _PATRONS.creator(
    _PATRON_SPECS,
    "code",
    "name",
    defaults={"kind": "individual", "consent_email": 0, "consent_post": 0},
    unique_field="code",
)
get_patron = _PATRONS.get
list_patrons = _PATRONS.lister("name", "kind", PATRON_KINDS)
update_patron = _PATRONS.updater(_PATRON_SPECS, unique_field="code")
set_patron_active = _PATRONS.active


def mailing_list(conn: Conn, *, channel: str) -> list[dict[str, Any]]:
    """Active patrons who consented to one channel."""
    column = {"email": "consent_email", "post": "consent_post"}.get(channel)
    if column is None:
        raise conflict("mailing_channel_invalid", "channel must be email or post")
    return query_dicts(
        conn,
        f"""
        SELECT id AS patron_id, code, name, email, phone
        FROM patrons
        WHERE active = 1 AND {column} = 1
        ORDER BY name, code
        """,
    )


MEMBERSHIP_TIERS = ("friend", "patron", "benefactor", "concession")
MEMBERSHIP_STATUSES = ("active", "lapsed", "cancelled")
MEMBERSHIP_TRANSITIONS = {
    "active": ("lapsed", "cancelled"),
    "lapsed": ("active", "cancelled"),
    "cancelled": (),
}


@dataclass(frozen=True)
class Membership(TimestampedRecord):
    patron_id: int
    tier: str
    starts_on: str
    ends_on: str
    fee_cents: int
    status: str
    notes: str


_MEMBERSHIPS = Family("memberships", Membership, "membership")
_MEMBERSHIP_SPECS: dict[str, FieldSpec] = {
    "tier": ("choice", MEMBERSHIP_TIERS),
    "fee_cents": ("money_cents", (0, 2_000_000_000, False)),
    "notes": ("optional_text", 500),
}
get_membership = _MEMBERSHIPS.get
update_membership = _MEMBERSHIPS.updater(_MEMBERSHIP_SPECS)
list_memberships = _MEMBERSHIPS.child_lister(
    get_patron, "patron_id", "starts_on", status_choices=MEMBERSHIP_STATUSES
)
set_membership_status = status_setter(
    "memberships",
    "membership",
    get_membership,
    MEMBERSHIP_STATUSES,
    MEMBERSHIP_TRANSITIONS,
)
