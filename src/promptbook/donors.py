"""Donors and donations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

KINDS = ("individual", "company", "foundation", "anonymous")


@dataclass(frozen=True)
class Donor(TimestampedRecord):
    name: str
    email: str
    kind: str
    notes: str
    active: int


_DONORS = Family("donors", Donor, "donor")
_SPECS: dict[str, FieldSpec] = {
    "name": ("text", 160),
    "email": ("optional_text", 160),
    "kind": ("choice", KINDS),
    "notes": ("optional_text", 500),
}

create_donor = _DONORS.creator(_SPECS, "name", defaults={"kind": "individual"})
get_donor = _DONORS.get
list_donors = _DONORS.lister("name", "kind", KINDS)
update_donor = _DONORS.updater(_SPECS)
set_donor_active = _DONORS.active


def donor_totals(conn: Conn) -> list[dict[str, object]]:
    """Received donation totals per donor, largest first."""
    return query_dicts(
        conn,
        """
        SELECT d.id AS donor_id, d.name AS donor_name,
               COUNT(g.id) AS donations,
               COALESCE(SUM(g.amount_cents), 0) AS total_cents
        FROM donors d
        LEFT JOIN donations g
          ON g.donor_id = d.id AND g.status = 'received'
        GROUP BY d.id, d.name
        ORDER BY total_cents DESC, d.name
        """,
    )


DONATION_STATUSES = ("pledged", "received", "refunded", "void")
DONATION_TRANSITIONS = {
    "pledged": ("received", "void"),
    "received": ("refunded",),
    "refunded": (),
    "void": ("pledged",),
}
METHODS = ("bank_transfer", "card", "cash", "cheque", "other")


@dataclass(frozen=True)
class Donation(TimestampedRecord):
    donor_id: int
    production_id: int | None
    donated_on: str
    amount_cents: int
    method: str
    campaign: str
    status: str
    notes: str


_DONATIONS = Family("donations", Donation, "donation")
_DONATION_SPECS: dict[str, FieldSpec] = {
    "amount_cents": ("money_cents", (0, 2_000_000_000, False)),
    "method": ("choice", METHODS),
    "campaign": ("optional_text", 120),
    "notes": ("optional_text", 500),
}

get_donation = _DONATIONS.get
update_donation = _DONATIONS.updater(_DONATION_SPECS)
set_donation_status = status_setter(
    "donations", "donation", get_donation, DONATION_STATUSES, DONATION_TRANSITIONS
)


def _donor_active(donor: Donor) -> None:
    if not donor.active:
        raise conflict("donor_inactive", "donor is inactive")


def _donation_amount(row: dict[str, Any]) -> None:
    if not row.get("amount_cents"):
        raise conflict("donation_amount_required", "a donation needs an amount")


create_donation = _DONATIONS.child_creator(
    get_donor,
    "donor_id",
    _DONATION_SPECS,
    defaults={
        "amount_cents": 0,
        "method": "bank_transfer",
        "status": "received",
    },
    dates=("donated_on",),
    required_dates=("donated_on",),
    refs=(("production_id", get_production),),
    parent_guard=_donor_active,
    row_guard=_donation_amount,
)


list_donations = _DONATIONS.lister("donated_on", {"status": DONATION_STATUSES}, active=False)


def campaign_totals(conn: Conn) -> list[dict[str, object]]:
    """Received totals per campaign, largest first."""
    return query_dicts(
        conn,
        """
        SELECT campaign, COUNT(*) AS donations,
               SUM(amount_cents) AS total_cents
        FROM donations
        WHERE status = 'received'
        GROUP BY campaign
        ORDER BY total_cents DESC, campaign
        """,
    )
