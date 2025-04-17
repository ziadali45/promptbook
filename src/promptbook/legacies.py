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
from promptbook.store import Conn, Stamp, audit_event, mutation, query_dicts, update_row
from promptbook.transitions import status_setter
from promptbook.validation import FieldSpec, clean_fields, require_present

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


def record_receipt(
    conn: Conn,
    pledge_id: int,
    *,
    actor: str,
    now: Stamp = None,
    **values: Any,
) -> LegacyReceipt:
    """Record an estate receipt, moving the pledge total with it."""
    received_on = values.pop("received_on", None)
    receipt_values = clean_fields(values, _RECEIPT_SPECS, partial=False)
    require_present(receipt_values, "legacy_receipt", "amount_cents")
    if not isinstance(received_on, str) or not received_on:
        raise conflict("legacy_receipt_date_required", "a receipt needs its date")
    amount = int(receipt_values["amount_cents"] or 0)
    if amount <= 0:
        raise conflict("legacy_receipt_amount_required", "a receipt needs an amount")
    with mutation(conn, actor, now) as (_actor, stamp):
        pledge = get_pledge(conn, pledge_id)
        if pledge.status not in ("notified", "probate", "received"):
            raise conflict("legacy_not_in_probate", "receipts follow notification")
        if pledge.received_cents + amount > pledge.estimated_cents:
            raise conflict("legacy_receipt_over_estimate", "revise the estimate before recording")
        receipt_row = {
            **receipt_values,
            "pledge_id": pledge_id,
            "received_on": received_on,
            "status": "received",
        }
        receipt = _RECEIPTS.create(conn, receipt_row, actor, now)
        update_row(
            conn,
            "legacy_pledges",
            pledge_id,
            {
                "received_cents": pledge.received_cents + amount,
                "updated_at": stamp,
            },
        )
        audit_event(
            conn, _actor, stamp, "legacy_receipt.recorded", "legacy_receipt", receipt.id, ""
        )
    return get_receipt(conn, receipt.id)


def reverse_receipt(conn: Conn, receipt_id: int, *, actor: str, now: Stamp = None) -> LegacyReceipt:
    """Reverse a receipt, unwinding the pledge total with it."""
    with mutation(conn, actor, now) as (_actor, stamp):
        receipt = get_receipt(conn, receipt_id)
        if receipt.status != "received":
            raise conflict("legacy_receipt_not_counted", "only a counted receipt reverses")
        pledge = get_pledge(conn, receipt.pledge_id)
        update_row(
            conn,
            "legacy_receipts",
            receipt_id,
            {"status": "reversed", "updated_at": stamp},
        )
        update_row(
            conn,
            "legacy_pledges",
            pledge.id,
            {
                "received_cents": pledge.received_cents - receipt.amount_cents,
                "updated_at": stamp,
            },
        )
        audit_event(
            conn, _actor, stamp, "legacy_receipt.reversed", "legacy_receipt", receipt_id, ""
        )
    return get_receipt(conn, receipt_id)


def _receipt_guard(conn: Conn, receipt: LegacyReceipt, target: str, extra: dict[str, Any]) -> None:
    if target == "reversed":
        raise conflict("legacy_reverse_via_reverse", "reverse through reverse so totals move")


set_receipt_status = status_setter(
    "legacy_receipts",
    "legacy_receipt",
    get_receipt,
    RECEIPT_STATUSES,
    RECEIPT_TRANSITIONS,
    guard=_receipt_guard,
)


def pledges_by_status(conn: Conn) -> list[dict[str, Any]]:
    """Legacy pledges and values grouped by pipeline status."""
    return query_dicts(
        conn,
        """
        SELECT status, COUNT(*) AS pledges,
               SUM(estimated_cents) AS estimated_cents,
               SUM(received_cents) AS received_cents,
               SUM(estimated_cents - received_cents) AS outstanding_cents
        FROM legacy_pledges
        GROUP BY status
        ORDER BY pledges DESC, status
        """,
    )


def receipts_by_year(conn: Conn) -> list[dict[str, Any]]:
    """Counted legacy receipts grouped by receipt year."""
    return query_dicts(
        conn,
        """
        SELECT substr(received_on, 1, 4) AS receipt_year,
               COUNT(*) AS receipts,
               COUNT(DISTINCT pledge_id) AS pledges,
               SUM(amount_cents) AS amount_cents
        FROM legacy_receipts
        WHERE status = 'received'
        GROUP BY receipt_year
        ORDER BY receipt_year
        """,
    )
