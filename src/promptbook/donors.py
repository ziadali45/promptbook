"""Donors and donations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict, validation
from promptbook.family import Family, Page, TimestampedRecord
from promptbook.productions import get_production
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.timeutil import parse_date
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields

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
    rows = query_dicts(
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
    return [dict(row) for row in rows]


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


def create_donation(
    conn: Conn,
    donor_id: int,
    *,
    actor: str,
    donated_on: str,
    production_id: int | None = None,
    now: Stamp = None,
    **values: Any,
) -> Donation:
    donor = get_donor(conn, donor_id)
    if not donor.active:
        raise conflict("donor_inactive", "donor is inactive")
    if production_id is not None:
        get_production(conn, production_id)
    cleaned = clean_fields(values, _DONATION_SPECS, partial=False)
    if not cleaned.get("amount_cents"):
        raise conflict("donation_amount_required", "a donation needs an amount")
    cleaned["method"] = cleaned.get("method") or "bank_transfer"
    row = {
        **cleaned,
        "donor_id": donor_id,
        "production_id": production_id,
        "donated_on": parse_date("donated_on", donated_on).isoformat(),
        "status": "received",
    }
    return _DONATIONS.create(conn, row, actor, now)


def list_donations(
    conn: Conn,
    *,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> Page[Donation]:
    if status is not None and status not in DONATION_STATUSES:
        raise validation("status_invalid", f"status must be one of {DONATION_STATUSES}")
    return _DONATIONS.page(conn, "donated_on", limit, offset, equals={"status": status})


def campaign_totals(conn: Conn) -> list[dict[str, object]]:
    """Received totals per campaign, largest first."""
    rows = query_dicts(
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
    return [dict(row) for row in rows]
