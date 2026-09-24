"""Ticket refund requests: approval before money moves.

A request caps seats and amount at what the sale actually
took; approval and payment are separate steps so the box
office can reconcile promised refunds against paid ones.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.permissions import check_segregation
from promptbook.store import Conn, Stamp, query_dicts
from promptbook.ticketing import get_sale
from promptbook.timeutil import parse_date

REFUND_REASONS = ("customer_request", "cancelled_show", "duplicate", "access")
REFUND_STATUSES = ("pending", "approved", "paid", "refused")


@dataclass(frozen=True)
class RefundRequest(TimestampedRecord):
    sale_id: int
    requested_on: str
    seats: int
    amount_cents: int
    reason: str
    status: str
    decided_by: str
    notes: str


_REQUESTS = Family("ticket_refund_requests", RefundRequest, "refund_request")
get_refund_request = _REQUESTS.get
list_refund_requests = _REQUESTS.child_lister(
    get_sale, "sale_id", "requested_on", status_choices=REFUND_STATUSES
)


def request_refund(
    conn: Conn,
    sale_id: int,
    *,
    actor: str,
    requested_on: str,
    seats: int = 1,
    amount_cents: int = 0,
    reason: str = "customer_request",
    now: Stamp = None,
) -> RefundRequest:
    """Open a refund request capped at the sale's own totals."""
    sale = get_sale(conn, sale_id)
    if reason not in REFUND_REASONS:
        raise validation("refund_reason", "unknown refund reason")
    if seats < 1 or seats > sale.quantity:
        raise conflict("refund_seats", "refund seats exceed the sale")
    if amount_cents < 0 or amount_cents > sale.total_cents:
        raise conflict("refund_amount", "refund amount exceeds the sale total")
    return _REQUESTS.create(
        conn,
        {
            "sale_id": sale.id,
            "requested_on": parse_date("requested_on", requested_on).isoformat(),
            "seats": seats,
            "amount_cents": amount_cents or seats * sale.unit_price_cents,
            "reason": reason,
            "status": "pending",
        },
        actor,
        now,
    )


def decide_refund(
    conn: Conn,
    request_id: int,
    *,
    actor: str,
    approve: bool = True,
    now: Stamp = None,
) -> RefundRequest:
    """Approve or refuse a pending refund request."""
    pending = get_refund_request(conn, request_id)
    if pending.status != "pending":
        raise conflict("refund_decided", "refund request is already decided")
    creator_row = conn.execute(
        "SELECT actor FROM audit_log WHERE entity = 'refund_request'"
        " AND entity_id = ? AND action = 'refund_request.created' LIMIT 1",
        (request_id,),
    ).fetchone()
    if creator_row is not None:
        check_segregation(str(creator_row[0]), actor)
    return _REQUESTS.update(
        conn,
        request_id,
        {"status": "approved" if approve else "refused", "decided_by": actor},
        actor,
        now,
    )


def pay_refund(conn: Conn, request_id: int, *, actor: str, now: Stamp = None) -> RefundRequest:
    """Mark an approved refund as paid out."""
    approved = get_refund_request(conn, request_id)
    if approved.status != "approved":
        raise conflict("refund_unapproved", "only approved refunds can be paid")
    return _REQUESTS.update(conn, request_id, {"status": "paid"}, actor, now)


def refund_liability(conn: Conn) -> dict[str, Any]:
    """Promised versus paid refund money across all sales."""
    refund_rows = query_dicts(
        conn,
        "SELECT status, amount_cents, seats FROM ticket_refund_requests",
        (),
    )
    promised = sum(
        int(row["amount_cents"]) for row in refund_rows if row["status"] in ("pending", "approved")
    )
    paid_out = sum(int(row["amount_cents"]) for row in refund_rows if row["status"] == "paid")
    return {
        "requests": len(refund_rows),
        "promised_cents": promised,
        "paid_cents": paid_out,
        "refused": sum(1 for row in refund_rows if row["status"] == "refused"),
        "seats_returned": sum(int(row["seats"]) for row in refund_rows),
        "paid_share_bp": share_bp(paid_out, promised + paid_out),
    }
