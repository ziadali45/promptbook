"""Ticket comp approvals: free seats need a second name.

Comps are capped at a tenth of capacity per performance;
the approver cannot be the requester, and pending comps
hold their seats against the cap until decided.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from promptbook.analytics_common import share_bp
from promptbook.errors import conflict, validation
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp, query_dicts

COMP_REASONS = ("press", "sponsor", "company", "access", "goodwill")
COMP_STATUSES = ("pending", "approved", "refused")


@dataclass(frozen=True)
class CompApproval(TimestampedRecord):
    performance_id: int
    requested_by: str
    seats: int
    reason: str
    approved_by: str
    status: str
    notes: str


_COMPS = Family("ticket_comp_approvals", CompApproval, "comp_approval")
get_comp_approval = _COMPS.get
list_comp_approvals = _COMPS.child_lister(
    get_performance, "performance_id", "id", status_choices=COMP_STATUSES
)


def _held_seats(conn: Conn, performance_id: int) -> int:
    comp_rows = query_dicts(
        conn,
        "SELECT seats FROM ticket_comp_approvals WHERE performance_id = ?"
        " AND status != 'refused'",
        (performance_id,),
    )
    return sum(int(row["seats"]) for row in comp_rows)


def request_comp_tickets(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    seats: int = 1,
    reason: str = "press",
    now: Stamp = None,
) -> CompApproval:
    """Request complimentary seats within the comp cap."""
    performance = get_performance(conn, performance_id)
    if reason not in COMP_REASONS:
        raise validation("comp_reason", "unknown comp reason")
    if seats < 1:
        raise validation("comp_seats", "comp seats must be positive")
    cap = max(1, performance.capacity // 10)
    if _held_seats(conn, performance.id) + seats > cap:
        raise conflict("comp_cap", "comps exceed a tenth of capacity")
    return _COMPS.create(
        conn,
        {
            "performance_id": performance.id,
            "requested_by": actor,
            "seats": seats,
            "reason": reason,
            "status": "pending",
        },
        actor,
        now,
    )


def decide_comp_tickets(
    conn: Conn,
    comp_id: int,
    *,
    actor: str,
    approve: bool = True,
    now: Stamp = None,
) -> CompApproval:
    """Approve or refuse a comp request, never your own."""
    comp = get_comp_approval(conn, comp_id)
    if comp.status != "pending":
        raise conflict("comp_decided", "comp request already decided")
    if actor == comp.requested_by:
        raise conflict("comp_self", "requester cannot approve their own comps")
    return _COMPS.update(
        conn,
        comp_id,
        {
            "status": "approved" if approve else "refused",
            "approved_by": actor,
        },
        actor,
        now,
    )


def comp_summary(conn: Conn, performance_id: int) -> dict[str, Any]:
    """Comp seats held against the cap for one performance."""
    performance = get_performance(conn, performance_id)
    comp_rows = query_dicts(
        conn,
        "SELECT seats, status, reason FROM ticket_comp_approvals"
        " WHERE performance_id = ?",
        (performance_id,),
    )
    approved_seats = sum(
        int(row["seats"]) for row in comp_rows if row["status"] == "approved"
    )
    cap = max(1, performance.capacity // 10)
    return {
        "performance_id": performance_id,
        "requests": len(comp_rows),
        "approved_seats": approved_seats,
        "pending_seats": sum(
            int(row["seats"]) for row in comp_rows if row["status"] == "pending"
        ),
        "cap_seats": cap,
        "cap_used_bp": share_bp(_held_seats(conn, performance_id), cap),
    }
