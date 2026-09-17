"""Aged debtor and creditor reports.

Split from ``invoices`` so payment recording and the
ageing arithmetic it feeds stay separately readable.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp, with_share
from promptbook.errors import conflict
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_date


def aged_debtors(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding invoices bucketed by days overdue."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT code, customer, due_on,
               amount_cents - paid_cents AS outstanding_cents,
               CAST(julianday(?) - julianday(due_on) AS INTEGER)
                   AS days_overdue
        FROM invoices
        WHERE status IN ('sent', 'part_paid')
        ORDER BY due_on, code
        """,
        (day,),
    )


def aged_creditors(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding bills bucketed by days overdue."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT supplier, category, due_on,
               amount_cents - paid_cents AS outstanding_cents,
               CAST(julianday(?) - julianday(due_on) AS INTEGER)
                   AS days_overdue
        FROM bills
        WHERE status IN ('received', 'approved', 'part_paid')
        ORDER BY due_on, supplier
        """,
        (day,),
    )


def receivables_by_customer(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding invoice balance and overdue share per customer."""
    receivable_day = as_of_date(as_of)
    receivables = query_dicts(
        conn,
        """
        SELECT customer, COUNT(*) AS invoices,
               SUM(amount_cents - paid_cents) AS outstanding_cents,
               SUM(CASE WHEN due_on < ? THEN amount_cents - paid_cents
                        ELSE 0 END) AS overdue_cents,
               MIN(due_on) AS earliest_due
        FROM invoices
        WHERE status IN ('sent', 'part_paid')
        GROUP BY customer
        ORDER BY outstanding_cents DESC, customer
        """,
        (receivable_day,),
    )
    return with_share(receivables, "overdue_bp", "overdue_cents", "outstanding_cents")


def payables_by_supplier(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding bill balance and overdue share per supplier."""
    payable_day = as_of_date(as_of)
    payables = query_dicts(
        conn,
        """
        SELECT supplier, COUNT(*) AS bills,
               SUM(amount_cents - paid_cents) AS outstanding_cents,
               SUM(CASE WHEN due_on < ? THEN amount_cents - paid_cents
                        ELSE 0 END) AS overdue_cents,
               SUM(status = 'disputed') AS disputed_bills
        FROM bills
        WHERE status IN ('approved', 'part_paid', 'disputed')
        GROUP BY supplier ORDER BY outstanding_cents DESC, supplier
        """,
        (payable_day,),
    )
    return with_share(payables, "overdue_bp", "overdue_cents", "outstanding_cents")


def collection_efficiency(conn: Conn, *, as_of: str) -> dict[str, Any]:
    """How much billed money has actually been collected.

    Drafts and cancellations are excluded; the overdue
    share is of what is still outstanding, so a small
    old debt cannot hide behind a large fresh book.
    """
    day = parse_date("as_of", as_of).isoformat()
    row = conn.execute(
        """
        SELECT COALESCE(SUM(amount_cents), 0) AS billed_cents,
               COALESCE(SUM(paid_cents), 0) AS collected_cents,
               COALESCE(SUM(CASE WHEN due_on < ?
                                  AND status IN ('sent', 'part_paid')
                                 THEN amount_cents - paid_cents END), 0)
                   AS overdue_cents,
               COUNT(*) AS invoices
        FROM invoices
        WHERE status NOT IN ('draft', 'cancelled')
        """,
        (day,),
    ).fetchone()
    billed, collected, overdue = int(row[0]), int(row[1]), int(row[2])
    outstanding = billed - collected
    return {
        "as_of": day,
        "invoices": int(row[3]),
        "billed_cents": billed,
        "collected_cents": collected,
        "outstanding_cents": outstanding,
        "overdue_cents": overdue,
        "collected_bp": share_bp(collected, billed),
        "overdue_bp": share_bp(overdue, outstanding),
    }


def payment_lag(conn: Conn) -> list[dict[str, Any]]:
    """Average days from issue to payment, per customer.

    Only fully paid invoices count, and lag is measured
    to the last payment, so part-payments do not flatter
    a slow payer.
    """
    return query_dicts(
        conn,
        """
        SELECT i.customer,
               COUNT(*) AS paid_invoices,
               CAST(AVG(julianday(last_paid.paid_on)
                        - julianday(i.issued_on)) AS INTEGER) AS avg_days,
               CAST(MAX(julianday(last_paid.paid_on)
                        - julianday(i.issued_on)) AS INTEGER) AS slowest_days,
               SUM(i.amount_cents) AS paid_cents
        FROM invoices i
        JOIN (
            SELECT invoice_id, MAX(paid_on) AS paid_on
            FROM payments
            WHERE invoice_id IS NOT NULL
            GROUP BY invoice_id
        ) last_paid ON last_paid.invoice_id = i.id
        WHERE i.status = 'paid'
        GROUP BY i.customer
        ORDER BY avg_days DESC, i.customer
        """,
    )


def customer_concentration(conn: Conn) -> dict[str, Any]:
    """How much of the receivable book one customer holds.

    A single venue or sponsor dominating outstanding
    invoices is a credit risk the ageing buckets do not
    show; this names the largest exposure and its share.
    """
    receivable_rows = query_dicts(
        conn,
        """
        SELECT customer,
               COUNT(*) AS open_invoices,
               SUM(amount_cents - paid_cents) AS outstanding_cents
        FROM invoices
        WHERE status IN ('sent', 'part_paid')
        GROUP BY customer
        ORDER BY outstanding_cents DESC, customer
        """,
    )
    total = sum(int(row["outstanding_cents"]) for row in receivable_rows)
    largest = receivable_rows[0] if receivable_rows else None
    return {
        "customers": len(receivable_rows),
        "outstanding_cents": total,
        "largest_customer": largest["customer"] if largest else None,
        "largest_cents": int(largest["outstanding_cents"]) if largest else 0,
        "largest_share_bp": share_bp(int(largest["outstanding_cents"]) if largest else 0, total),
        "by_customer": receivable_rows,
    }


def invoice_ageing_buckets(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Outstanding invoices grouped into ageing buckets."""
    day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT CASE
                 WHEN due_on >= ? THEN 'current'
                 WHEN julianday(?) - julianday(due_on) <= 30 THEN '1-30'
                 WHEN julianday(?) - julianday(due_on) <= 60 THEN '31-60'
                 ELSE 'over-60'
               END AS bucket,
               COUNT(*) AS invoices,
               SUM(amount_cents - paid_cents) AS outstanding_cents
        FROM invoices
        WHERE status IN ('sent', 'part_paid')
        GROUP BY bucket
        ORDER BY MIN(due_on)
        """,
        (day, day, day),
    )


def due_next_days(conn: Conn, *, as_of: str, days: int = 14) -> dict[str, Any]:
    """Receivables and payables falling due in a window.

    The fortnight view a treasurer actually uses: what
    should arrive, what must leave, and the net if
    everyone pays on the day.
    """
    start = parse_date("as_of", as_of)
    if days <= 0:
        raise conflict("days_required", "days must be positive")
    end = start.fromordinal(start.toordinal() + days)
    incoming = conn.execute(
        """
        SELECT COUNT(*), COALESCE(SUM(amount_cents - paid_cents), 0)
        FROM invoices
        WHERE status IN ('sent', 'part_paid') AND due_on BETWEEN ? AND ?
        """,
        (start.isoformat(), end.isoformat()),
    ).fetchone()
    outgoing = conn.execute(
        """
        SELECT COUNT(*), COALESCE(SUM(amount_cents - paid_cents), 0)
        FROM bills
        WHERE status IN ('received', 'approved', 'part_paid')
          AND due_on BETWEEN ? AND ?
        """,
        (start.isoformat(), end.isoformat()),
    ).fetchone()
    return {
        "as_of": start.isoformat(),
        "until": end.isoformat(),
        "invoices_due": int(incoming[0]),
        "incoming_cents": int(incoming[1]),
        "bills_due": int(outgoing[0]),
        "outgoing_cents": int(outgoing[1]),
        "net_cents": int(incoming[1]) - int(outgoing[1]),
    }


def bill_ageing_buckets(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Payable bills grouped by how long they have waited."""
    ageing_day = parse_date("as_of", as_of).isoformat()
    return query_dicts(
        conn,
        """
        SELECT CASE
                 WHEN due_on >= ? THEN 'not-due'
                 WHEN julianday(?) - julianday(due_on) <= 30 THEN 'due-30'
                 ELSE 'due-over-30'
               END AS bucket,
               COUNT(*) AS bills,
               SUM(amount_cents - paid_cents) AS payable_cents
        FROM bills
        WHERE status IN ('received', 'approved', 'part_paid')
        GROUP BY bucket
        ORDER BY MIN(due_on)
        """,
        (ageing_day, ageing_day),
    )


def invoice_size_bands(conn: Conn) -> list[dict[str, Any]]:
    """Open invoices grouped by outstanding size band.

    A few large debts need a phone call; many small
    ones need a mail merge. The bands keep the chase
    strategy honest about which problem it has.
    """
    receivable_rows = query_dicts(
        conn,
        """
        SELECT amount_cents - paid_cents AS outstanding_cents
        FROM invoices WHERE status IN ('sent', 'part_paid')
        """,
    )
    bands = {"under_100": [0, 0], "100_to_1000": [0, 0], "over_1000": [0, 0]}
    for row in receivable_rows:
        owed = int(row["outstanding_cents"])
        label = "under_100" if owed < 10000 else "100_to_1000" if owed <= 100000 else "over_1000"
        bands[label][0] += 1
        bands[label][1] += owed
    total_owed = sum(owed for _count, owed in bands.values())
    return [
        {
            "band": label,
            "invoices": count,
            "outstanding_cents": owed,
            "share_bp": share_bp(owed, total_owed),
        }
        for label, (count, owed) in bands.items()
    ]
