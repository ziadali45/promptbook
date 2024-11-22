"""Company-operations analytics.

Cross-family reports over auditions, payroll, vouchers,
insurance, literary, workshops, storage, keys, and
sponsors, in the same basis-point style as the other
analytics modules.
"""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, share_bp, window, with_share
from promptbook.store import Conn, query_dicts


def audition_funnel(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Booked to seen to offered conversion per production."""
    funnel_start, funnel_end = window(since, until)
    funnel = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title,
               COUNT(a.id) AS booked,
               COALESCE(SUM(a.status = 'seen'), 0) AS seen,
               COALESCE(SUM(a.decision = 'offered'), 0) AS offered,
               COALESCE(SUM(a.decision = 'reserve'), 0) AS reserves,
               COALESCE(SUM(a.status = 'no_show'), 0) AS no_shows
        FROM productions p
        JOIN audition_sessions s ON s.production_id = p.id
        LEFT JOIN auditionees a ON a.session_id = s.id
        WHERE s.session_on BETWEEN ? AND ?
        GROUP BY p.id, p.title ORDER BY booked DESC, p.title
        """,
        (funnel_start, funnel_end),
    )
    return with_share(funnel, "seen_bp", "seen", "booked")


def payroll_cost_trend(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Gross and net payroll per period start month."""
    payroll_start, payroll_end = window(since, until)
    return query_dicts(
        conn,
        """
        SELECT substr(r.period_start, 1, 7) AS month,
               COUNT(DISTINCT r.id) AS runs,
               COUNT(l.id) AS lines,
               COALESCE(SUM(l.gross_cents), 0) AS gross_cents,
               COALESCE(SUM(l.deductions_cents), 0) AS deductions_cents,
               COALESCE(SUM(l.net_cents), 0) AS net_cents
        FROM payroll_runs r
        LEFT JOIN payslip_lines l
          ON l.run_id = r.id AND l.status != 'void'
        WHERE r.period_start BETWEEN ? AND ?
          AND r.status != 'cancelled'
        GROUP BY month ORDER BY month
        """,
        (payroll_start, payroll_end),
    )


def voucher_breakage(conn: Conn, *, as_of: str) -> dict[str, Any]:
    """Expired unspent voucher balance against face issued."""
    breakage_day = as_of_date(as_of)
    totals = query_dicts(
        conn,
        """
        SELECT COUNT(*) AS vouchers,
               COALESCE(SUM(face_cents), 0) AS face_cents,
               COALESCE(SUM(balance_cents), 0) AS balance_cents,
               COALESCE(SUM(CASE WHEN expires_on IS NOT NULL
                                  AND expires_on < ?
                            THEN balance_cents ELSE 0 END), 0)
                   AS expired_balance_cents
        FROM gift_vouchers WHERE status != 'cancelled'
        """,
        (breakage_day,),
    )[0]
    totals["breakage_bp"] = share_bp(
        int(totals["expired_balance_cents"]), int(totals["face_cents"])
    )
    totals["redeemed_cents"] = int(totals["face_cents"]) - int(totals["balance_cents"])
    return totals


def insurance_exposure(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Cover, premiums, and open claims per policy kind."""
    exposure_day = as_of_date(as_of)
    return query_dicts(
        conn,
        """
        SELECT p.kind, COUNT(DISTINCT p.id) AS policies,
               SUM(p.cover_cents) AS cover_cents,
               SUM(p.premium_cents) AS premium_cents,
               COALESCE(SUM(CASE WHEN c.status IN ('open', 'assessing')
                            THEN c.amount_cents - c.settled_cents
                            ELSE 0 END), 0) AS open_claim_cents,
               COALESCE(SUM(c.status IN ('open', 'assessing')), 0)
                   AS open_claims
        FROM insurance_policies p
        LEFT JOIN insurance_claims c ON c.policy_id = p.id
        WHERE p.status = 'active' AND p.starts_on <= ? AND p.ends_on >= ?
        GROUP BY p.kind ORDER BY cover_cents DESC, p.kind
        """,
        (exposure_day, exposure_day),
    )


def literary_pipeline(conn: Conn) -> list[dict[str, Any]]:
    """Submissions and reader scores per reading status."""
    pipeline = query_dicts(
        conn,
        """
        SELECT s.status, COUNT(DISTINCT s.id) AS submissions,
               COUNT(r.id) AS reports,
               COALESCE(ROUND(AVG(r.score)), 0) AS mean_score
        FROM script_submissions s
        LEFT JOIN reader_reports r ON r.submission_id = s.id
        GROUP BY s.status ORDER BY submissions DESC, s.status
        """,
    )
    total = sum(int(row["submissions"]) for row in pipeline)
    for row in pipeline:
        row["share_bp"] = share_bp(int(row["submissions"]), total)
    return pipeline


def workshop_fill(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Booked places against capacity per workshop."""
    workshop_start, workshop_end = window(since, until)
    fill = query_dicts(
        conn,
        """
        SELECT w.id AS workshop_id, w.code, w.title, w.session_on,
               w.capacity,
               COALESCE(SUM(CASE WHEN e.status IN ('booked', 'attended')
                            THEN e.places ELSE 0 END), 0) AS booked_places,
               COALESCE(SUM(e.paid_cents), 0) AS paid_cents
        FROM workshops w
        LEFT JOIN workshop_enrolments e ON e.workshop_id = w.id
        WHERE w.session_on BETWEEN ? AND ?
          AND w.status != 'cancelled'
        GROUP BY w.id, w.code, w.title, w.session_on, w.capacity
        ORDER BY w.session_on, w.code
        """,
        (workshop_start, workshop_end),
    )
    return with_share(fill, "fill_bp", "booked_places", "capacity")


def storage_pressure(conn: Conn) -> list[dict[str, Any]]:
    """Held items against capacity and cost per storage unit."""
    pressure = query_dicts(
        conn,
        """
        SELECT u.id AS unit_id, u.code, u.name, u.capacity_items,
               u.monthly_cost_cents,
               COALESCE(SUM(CASE WHEN i.status = 'stored'
                            THEN i.quantity ELSE 0 END), 0) AS held_items
        FROM storage_units u
        LEFT JOIN stored_items i ON i.unit_id = u.id
        WHERE u.active = 1
        GROUP BY u.id, u.code, u.name, u.capacity_items,
                 u.monthly_cost_cents
        ORDER BY held_items DESC, u.code
        """,
    )
    return with_share(pressure, "used_bp", "held_items", "capacity_items")


def key_risk(conn: Conn, *, as_of: str) -> dict[str, Any]:
    """Copies out, overdue, and lost across the key register."""
    key_day = as_of_date(as_of)
    totals = query_dicts(
        conn,
        """
        SELECT COUNT(DISTINCT k.id) AS keys,
               (SELECT COALESCE(SUM(copies), 0) FROM access_keys
                WHERE active = 1) AS copies,
               COALESCE(SUM(l.status = 'out'), 0) AS copies_out,
               COALESCE(SUM(l.status = 'lost'), 0) AS copies_lost,
               COALESCE(SUM(l.status = 'out' AND l.due_on IS NOT NULL
                            AND l.due_on < ?), 0) AS overdue
        FROM access_keys k
        LEFT JOIN key_loans l ON l.key_id = k.id
        WHERE k.active = 1
        """,
        (key_day,),
    )[0]
    totals["out_bp"] = share_bp(int(totals["copies_out"]), int(totals["copies"]))
    totals["as_of"] = key_day
    return totals


def sponsor_pipeline(conn: Conn) -> list[dict[str, Any]]:
    """Pledges, receipts, and undelivered benefits per status."""
    return query_dicts(
        conn,
        """
        SELECT s.status, COUNT(DISTINCT s.id) AS sponsors,
               SUM(s.pledged_cents) AS pledged_cents,
               SUM(s.received_cents) AS received_cents,
               COALESCE(SUM(b.status = 'promised'), 0)
                   AS promised_benefits,
               COALESCE(SUM(b.status = 'delivered'), 0)
                   AS delivered_benefits
        FROM sponsors s
        LEFT JOIN sponsor_benefits b ON b.sponsor_id = s.id
        GROUP BY s.status ORDER BY pledged_cents DESC, s.status
        """,
    )


def vehicle_fleet(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Fleet size, bookings, and distance per vehicle kind."""
    fleet_day = as_of_date(as_of)
    return query_dicts(
        conn,
        """
        SELECT v.kind, COUNT(DISTINCT v.id) AS vehicles,
               COUNT(b.id) AS bookings,
               COALESCE(SUM(b.status = 'out'), 0) AS out_now,
               COALESCE(SUM(CASE WHEN b.odometer_end IS NOT NULL
                                  AND b.odometer_start IS NOT NULL
                            THEN b.odometer_end - b.odometer_start
                            ELSE 0 END), 0) AS distance_km,
               COALESCE(SUM(v.insured_until IS NOT NULL
                            AND v.insured_until < ?), 0)
                   AS insurance_lapsed
        FROM vehicles v
        LEFT JOIN vehicle_bookings b
          ON b.vehicle_id = v.id AND b.status != 'cancelled'
        WHERE v.active = 1
        GROUP BY v.kind ORDER BY vehicles DESC, v.kind
        """,
        (fleet_day,),
    )


def media_rights_risk(conn: Conn, *, as_of: str) -> dict[str, Any]:
    """Assets by rights state: live, expiring, lapsed, retired."""
    rights_day = as_of_date(as_of)
    totals = query_dicts(
        conn,
        """
        SELECT COUNT(*) AS assets,
               COALESCE(SUM(status = 'cleared'), 0) AS cleared,
               COALESCE(SUM(status = 'retired'), 0) AS retired,
               COALESCE(SUM(status != 'retired'
                            AND rights_until IS NOT NULL
                            AND rights_until < ?), 0) AS lapsed,
               COALESCE(SUM(status != 'retired'
                            AND rights_until IS NOT NULL
                            AND rights_until >= ?
                            AND rights_until <= date(?, '+60 days')),
                        0) AS expiring_soon
        FROM media_assets
        """,
        (rights_day, rights_day, rights_day),
    )[0]
    totals["lapsed_bp"] = share_bp(int(totals["lapsed"]), int(totals["assets"]))
    totals["as_of"] = rights_day
    return totals
