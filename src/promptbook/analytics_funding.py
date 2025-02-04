"""Funding analytics: donor retention, grants, ageing, disputes."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import (
    as_of_date,
    share_bp,
    window,
    with_share,
    with_total_share,
)
from promptbook.store import Conn, query_dicts


def donor_retention(conn: Conn, *, since: str, until: str) -> dict[str, Any]:
    """Donors active in a window who had also given before it."""
    retention_start, retention_end = window(since, until)
    retention_rows = query_dicts(
        conn,
        """
        SELECT COUNT(DISTINCT donor_id) AS donors,
               COUNT(DISTINCT CASE WHEN donor_id IN (
                   SELECT donor_id FROM donations
                   WHERE status = 'received' AND donated_on < ?
               ) THEN donor_id END) AS returning_donors,
               COALESCE(SUM(amount_cents), 0) AS received_cents
        FROM donations
        WHERE status = 'received' AND donated_on BETWEEN ? AND ?
        """,
        (retention_start, retention_start, retention_end),
    )
    retention_result = dict(retention_rows[0])
    retention_result["retention_bp"] = share_bp(
        int(retention_result["returning_donors"]), int(retention_result["donors"])
    )
    retention_result["new_donors"] = int(retention_result["donors"]) - int(
        retention_result["returning_donors"]
    )
    return retention_result


def grant_restriction_mix(conn: Conn) -> list[dict[str, Any]]:
    """Awarded grant money split by restriction, received vs pending."""
    buckets = query_dicts(
        conn,
        """
        SELECT restricted, COUNT(*) AS grants,
               COALESCE(SUM(amount_cents), 0) AS awarded_cents,
               COALESCE(SUM(received_cents), 0) AS received_cents,
               COALESCE(SUM(amount_cents - received_cents), 0)
                   AS pending_cents
        FROM grants
        WHERE status IN ('awarded', 'receiving')
        GROUP BY restricted ORDER BY restricted DESC
        """,
    )
    return with_share(buckets, "received_bp", "received_cents", "awarded_cents")


def invoice_ageing_buckets(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Open receivables bucketed by days past due."""
    ageing_day = as_of_date(as_of)
    ageing_buckets = query_dicts(
        conn,
        """
        SELECT CASE
                 WHEN due_on >= ? THEN 'current'
                 WHEN julianday(?) - julianday(due_on) <= 30 THEN '1-30'
                 WHEN julianday(?) - julianday(due_on) <= 60 THEN '31-60'
                 WHEN julianday(?) - julianday(due_on) <= 90 THEN '61-90'
                 ELSE 'over-90'
               END AS bucket,
               COUNT(*) AS invoices,
               COALESCE(SUM(amount_cents - paid_cents), 0)
                   AS outstanding_cents
        FROM invoices
        WHERE status IN ('sent', 'part_paid')
        GROUP BY bucket
        """,
        (ageing_day, ageing_day, ageing_day, ageing_day),
    )
    bucket_order = {"current": 0, "1-30": 1, "31-60": 2, "61-90": 3, "over-90": 4}
    ageing_buckets.sort(
        key=lambda ageing_bucket: bucket_order[str(ageing_bucket["bucket"])]
    )
    ageing_total = sum(
        int(ageing_bucket["outstanding_cents"]) for ageing_bucket in ageing_buckets
    )
    for ageing_bucket in ageing_buckets:
        ageing_bucket["share_bp"] = share_bp(
            int(ageing_bucket["outstanding_cents"]), ageing_total
        )
    return ageing_buckets


def disputed_bill_exposure(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Disputed supplier bills, oldest dispute first."""
    disputes = query_dicts(
        conn,
        """
        SELECT supplier, COUNT(*) AS bills,
               COALESCE(SUM(amount_cents - paid_cents), 0)
                   AS disputed_cents,
               MIN(due_on) AS earliest_due,
               CAST(julianday(?) - julianday(MIN(due_on)) AS INTEGER)
                   AS days_overdue
        FROM bills
        WHERE status = 'disputed'
        GROUP BY supplier ORDER BY disputed_cents DESC, supplier
        """,
        (as_of_date(as_of),),
    )
    return with_total_share(disputes, "dispute_share_bp", "disputed_cents")
