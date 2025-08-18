"""Ticket waitlist: first come, first served for sold-out shows."""

from __future__ import annotations

from dataclasses import dataclass

from promptbook.errors import conflict
from promptbook.family import Family, TimestampedRecord
from promptbook.performances import get_performance
from promptbook.store import Conn, Stamp
from promptbook.timeutil import parse_date

STATUSES = ("waiting", "offered", "left", "fulfilled")


@dataclass(frozen=True)
class WaitlistEntry(TimestampedRecord):
    performance_id: int
    buyer_name: str
    buyer_email: str
    quantity: int
    status: str
    joined_on: str
    offered_on: str | None
    notes: str


_WAITLIST = Family("ticket_waitlist", WaitlistEntry, "waitlist_entry")
get_waitlist_entry = _WAITLIST.get
list_waitlist = _WAITLIST.child_lister(
    get_performance, "performance_id", "joined_on", status_choices=STATUSES
)


def join_waitlist(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    buyer_email: str,
    joined_on: str,
    quantity: int = 1,
    buyer_name: str = "",
    now: Stamp = None,
) -> WaitlistEntry:
    """Join the waitlist for a performance, first come first served."""
    get_performance(conn, performance_id)
    email = buyer_email.strip()
    if not email:
        raise conflict("buyer_email_required", "an email is required")
    if quantity <= 0:
        raise conflict("waitlist_quantity_required", "quantity must be positive")
    duplicate = conn.execute(
        """
        SELECT id FROM ticket_waitlist
        WHERE performance_id = ? AND lower(buyer_email) = lower(?)
          AND status IN ('waiting', 'offered')
        """,
        (performance_id, email),
    ).fetchone()
    if duplicate is not None:
        raise conflict("already_waitlisted", "buyer is already on this waitlist")
    return _WAITLIST.create(
        conn,
        {
            "performance_id": performance_id,
            "buyer_name": buyer_name.strip(),
            "buyer_email": email,
            "quantity": quantity,
            "status": "waiting",
            "joined_on": parse_date("joined_on", joined_on).isoformat(),
            "offered_on": None,
            "notes": "",
        },
        actor,
        now,
    )


def offer_next_waitlist(
    conn: Conn,
    performance_id: int,
    *,
    actor: str,
    offered_on: str,
    now: Stamp = None,
) -> WaitlistEntry | None:
    """Offer returned seats to the longest-waiting buyer.

    Returns ``None`` when nobody is waiting, so the box
    office can call it after every refund without first
    checking the queue depth.
    """
    get_performance(conn, performance_id)
    row = conn.execute(
        """
        SELECT id FROM ticket_waitlist
        WHERE performance_id = ? AND status = 'waiting'
        ORDER BY joined_on, id LIMIT 1
        """,
        (performance_id,),
    ).fetchone()
    if row is None:
        return None
    return _WAITLIST.update(
        conn,
        int(row[0]),
        {
            "status": "offered",
            "offered_on": parse_date("offered_on", offered_on).isoformat(),
        },
        actor,
        now,
    )


def leave_waitlist(conn: Conn, entry_id: int, *, actor: str, now: Stamp = None) -> WaitlistEntry:
    """Remove a buyer from the waitlist at their request."""
    entry = get_waitlist_entry(conn, entry_id)
    if entry.status not in ("waiting", "offered"):
        raise conflict("waitlist_entry_closed", "this waitlist entry is closed")
    return _WAITLIST.update(conn, entry_id, {"status": "left"}, actor, now)


def waitlist_depth(conn: Conn, performance_id: int) -> dict[str, int]:
    """Queue depth and seats wanted for one performance."""
    get_performance(conn, performance_id)
    row = conn.execute(
        """
        SELECT SUM(status = 'waiting') AS waiting,
               SUM(status = 'offered') AS offered,
               COALESCE(SUM(CASE WHEN status IN ('waiting', 'offered')
                                 THEN quantity END), 0) AS seats_wanted
        FROM ticket_waitlist WHERE performance_id = ?
        """,
        (performance_id,),
    ).fetchone()
    return {
        "performance_id": performance_id,
        "waiting": int(row[0] or 0),
        "offered": int(row[1] or 0),
        "seats_wanted": int(row[2]),
    }


def fulfil_waitlist(conn: Conn, entry_id: int, *, actor: str, now: Stamp = None) -> WaitlistEntry:
    """Mark an offered waitlist entry as fulfilled by a sale."""
    entry = get_waitlist_entry(conn, entry_id)
    if entry.status != "offered":
        raise conflict("waitlist_not_offered", "only an offered entry can be fulfilled")
    return _WAITLIST.update(conn, entry_id, {"status": "fulfilled"}, actor, now)
