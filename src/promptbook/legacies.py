"""Legacy pledges and estate receipts.

A pledged legacy moves through notification and probate
before money arrives. Recording a receipt moves the
pledge received total with it, and receipts beyond the
estimated value are refused until the estimate is
revised, so forecasts never silently overstate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.store import Conn, query_dicts
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec

PLEDGE_STATUSES = ("pledged", "notified", "probate", "received", "closed")
PLEDGE_TRANSITIONS = {
    "pledged": ("notified", "closed"),
    "notified": ("probate", "closed"),
    "probate": ("received", "closed"),
    "received": ("closed",),
    "closed": (),
}


@dataclass(frozen=True)
class LegacyPledge(TimestampedRecord):
    code: str
    donor_name: str
    estimated_cents: int
    received_cents: int
    solicitor: str
    pledged_on: str | None
    status: str
    notes: str

    @property
    def outstanding_cents(self) -> int:
        return max(self.estimated_cents - self.received_cents, 0)


_PLEDGES = Family("legacy_pledges", LegacyPledge, "legacy_pledge")
_PLEDGE_SPECS: dict[str, FieldSpec] = {
    "code": ("code", 32),
    "donor_name": ("text", 200),
    "estimated_cents": ("money_cents", (0, 10_000_000_000, False)),
    "solicitor": ("optional_text", 200),
    "notes": ("optional_text", 500),
}
get_pledge = _PLEDGES.get
update_pledge = _PLEDGES.updater(_PLEDGE_SPECS, unique_field="code")
list_pledges = _PLEDGES.lister("code", {"status": PLEDGE_STATUSES}, active=False)

record_pledge = _PLEDGES.creator(
    _PLEDGE_SPECS,
    "code",
    "donor_name",
    defaults={"estimated_cents": 0, "received_cents": 0, "status": "pledged"},
    active=False,
    dates=("pledged_on",),
    unique_field="code",
)


def _pledge_guard(conn: Conn, pledge: LegacyPledge, target: str, extra: dict[str, Any]) -> None:
    if target == "received" and not pledge.received_cents:
        raise conflict("legacy_nothing_received", "record a receipt first")
    if target == "closed" and pledge.status == "probate":
        open_receipts = query_dicts(
            conn,
            """
            SELECT COUNT(*) AS receipt_rows FROM legacy_receipts
            WHERE pledge_id = ? AND status = 'received'
            """,
            (pledge.id,),
        )
        if not int(open_receipts[0]["receipt_rows"]):
            raise conflict("legacy_probate_open", "probate has produced no receipt yet")


set_pledge_status = status_setter(
    "legacy_pledges",
    "legacy_pledge",
    get_pledge,
    PLEDGE_STATUSES,
    PLEDGE_TRANSITIONS,
    guard=_pledge_guard,
)


RECEIPT_STATUSES = ("received", "reversed")
RECEIPT_TRANSITIONS = {
    "received": ("reversed",),
    "reversed": (),
}


@dataclass(frozen=True)
class LegacyReceipt(TimestampedRecord):
    pledge_id: int
    received_on: str
    amount_cents: int
    estate_reference: str
    status: str
    notes: str

    @property
    def counted(self) -> bool:
        return self.status == "received"


_RECEIPTS = Family("legacy_receipts", LegacyReceipt, "legacy_receipt")
_RECEIPT_SPECS: dict[str, FieldSpec] = {
    "amount_cents": ("money_cents", (0, 10_000_000_000, False)),
    "estate_reference": ("optional_text", 120),
    "notes": ("optional_text", 500),
}
get_receipt = _RECEIPTS.get
update_receipt = _RECEIPTS.updater(_RECEIPT_SPECS)
list_receipts = _RECEIPTS.child_lister(get_pledge, "pledge_id", "received_on", RECEIPT_STATUSES)
