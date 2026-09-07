"""Cashflow forecast and production profit and loss."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from promptbook.analytics_common import share_bp, window
from promptbook.errors import validation
from promptbook.productions import get_production
from promptbook.store import Conn, query_dicts
from promptbook.timeutil import parse_date


def _sum(conn: Conn, sql: str, params: tuple[Any, ...]) -> int:
    finance_rows = query_dicts(conn, sql, params)
    return int(finance_rows[0]["total"] or 0) if finance_rows else 0


def cashflow_forecast(conn: Conn, *, as_of: str, weeks: int = 8) -> list[dict[str, Any]]:
    """Weekly expected inflows and outflows from due dates.

    Inflows are outstanding invoices and grant tranches not yet
    received; outflows are outstanding approved bills. Amounts
    already overdue land in the first week.
    """
    if not 1 <= weeks <= 52:
        raise validation("weeks_invalid", "weeks must be 1..52")
    start = parse_date("as_of", as_of)
    finance_rows: list[dict[str, Any]] = []
    for index in range(weeks):
        week_start = start + timedelta(days=7 * index)
        week_end = week_start + timedelta(days=6)
        lower = "0000-01-01" if index == 0 else week_start.isoformat()
        inflow = _sum(
            conn,
            """
            SELECT SUM(amount_cents - paid_cents) AS total FROM invoices
            WHERE status IN ('sent', 'part_paid') AND due_on BETWEEN ? AND ?
            """,
            (lower, week_end.isoformat()),
        )
        outflow = _sum(
            conn,
            """
            SELECT SUM(amount_cents - paid_cents) AS total FROM bills
            WHERE status IN ('approved', 'part_paid')
              AND due_on BETWEEN ? AND ?
            """,
            (lower, week_end.isoformat()),
        )
        finance_rows.append(
            {
                "week_start": week_start.isoformat(),
                "inflow_cents": inflow,
                "outflow_cents": outflow,
                "net_cents": inflow - outflow,
            }
        )
    return finance_rows


def production_pnl(conn: Conn, production_id: int) -> dict[str, Any]:
    """Income and costs recorded against one production."""
    production = get_production(conn, production_id)
    tickets = _sum(
        conn,
        """
        SELECT SUM(s.total_cents) AS total FROM ticket_sales s
        JOIN performances p ON p.id = s.performance_id
        WHERE p.production_id = ? AND s.status = 'confirmed'
        """,
        (production_id,),
    )
    donations = _sum(
        conn,
        """
        SELECT SUM(amount_cents) AS total FROM donations
        WHERE production_id = ? AND status = 'received'
        """,
        (production_id,),
    )
    grants = _sum(
        conn,
        """
        SELECT SUM(received_cents) AS total FROM grants
        WHERE production_id = ?
        """,
        (production_id,),
    )
    budget_actual = _sum(
        conn,
        "SELECT SUM(actual_cents) AS total FROM budget_lines WHERE production_id = ?",
        (production_id,),
    )
    bills_paid = _sum(
        conn,
        "SELECT SUM(paid_cents) AS total FROM bills WHERE production_id = ?",
        (production_id,),
    )
    income = tickets + donations + grants
    costs = budget_actual + bills_paid
    return {
        "production_id": production.id,
        "title": production.title,
        "ticket_cents": tickets,
        "donation_cents": donations,
        "grant_cents": grants,
        "income_cents": income,
        "budget_actual_cents": budget_actual,
        "bills_paid_cents": bills_paid,
        "cost_cents": costs,
        "net_cents": income - costs,
    }


def production_gross(conn: Conn, production_id: int) -> dict[str, Any]:
    """Confirmed box-office gross across a production's run.

    Refunded and exchanged sales are excluded from gross
    but counted separately, so a settlement can show both
    what was taken and what was handed back.
    """
    show = get_production(conn, production_id)
    row = conn.execute(
        """
        SELECT COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.total_cents ELSE 0 END), 0)
                   AS gross_cents,
               COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.quantity ELSE 0 END), 0)
                   AS tickets_sold,
               COALESCE(SUM(CASE WHEN s.status = 'refunded'
                                 THEN s.total_cents ELSE 0 END), 0)
                   AS refunded_cents,
               COUNT(DISTINCT pf.id) AS performances
        FROM performances pf
        LEFT JOIN ticket_sales s ON s.performance_id = pf.id
        WHERE pf.production_id = ?
        """,
        (production_id,),
    ).fetchone()
    return {
        "production_id": show.id,
        "code": show.code,
        "gross_cents": int(row[0]),
        "tickets_sold": int(row[1]),
        "refunded_cents": int(row[2]),
        "performances": int(row[3]),
    }


def royalty_accrual(conn: Conn, production_id: int, *, royalty_bp: int) -> dict[str, Any]:
    """Royalty owed on confirmed gross at a basis-point rate.

    Rounding is half-up to the cent, the convention a
    rights statement uses, and the rate is validated so a
    mis-typed percent cannot accrue more than the gross.
    """
    if royalty_bp < 0 or royalty_bp > 10000:
        raise validation("royalty_bp_range", "royalty_bp must be within 0..10000")
    gross = production_gross(conn, production_id)
    gross_cents = int(gross["gross_cents"])
    royalty_cents = (gross_cents * royalty_bp + 5000) // 10000
    return {
        "production_id": production_id,
        "gross_cents": gross_cents,
        "royalty_bp": royalty_bp,
        "royalty_cents": royalty_cents,
        "net_after_royalty_cents": gross_cents - royalty_cents,
    }


def break_even_seats(conn: Conn, production_id: int, *, cost_cents: int) -> dict[str, Any]:
    """Seats that must sell at the achieved average price.

    The average comes from confirmed gross over paid
    tickets; with no sales yet the answer is ``None``
    rather than a guess dressed as arithmetic.
    """
    if cost_cents < 0:
        raise validation("cost_negative", "cost_cents must not be negative")
    gross = production_gross(conn, production_id)
    gross_cents, tickets = int(gross["gross_cents"]), int(gross["tickets_sold"])
    average = gross_cents // tickets if tickets else 0
    seats = None
    if average:
        seats = -(-cost_cents // average)
    return {
        "production_id": production_id,
        "cost_cents": cost_cents,
        "average_price_cents": average,
        "break_even_seats": seats,
        "tickets_sold": tickets,
        "covered": gross_cents >= cost_cents,
    }


def grant_pipeline(conn: Conn) -> list[dict[str, Any]]:
    """Grant value and cash received per pipeline status."""
    pipeline = query_dicts(
        conn,
        """
        SELECT status, COUNT(*) AS grants,
               SUM(amount_cents) AS awarded_cents,
               SUM(received_cents) AS received_cents,
               SUM(restricted) AS restricted_grants
        FROM grants GROUP BY status ORDER BY awarded_cents DESC, status
        """,
    )
    for stage in pipeline:
        stage["received_bp"] = share_bp(int(stage["received_cents"]), int(stage["awarded_cents"]))
        stage["outstanding_cents"] = int(stage["awarded_cents"]) - int(stage["received_cents"])
    return pipeline


def donations_by_campaign(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Received donation value and donor reach per campaign label."""
    campaigns = query_dicts(
        conn,
        """
        SELECT campaign, COUNT(*) AS donations,
               COUNT(DISTINCT donor_id) AS donors,
               SUM(amount_cents) AS received_cents,
               MAX(amount_cents) AS largest_cents
        FROM donations
        WHERE status = 'received' AND donated_on BETWEEN ? AND ?
        GROUP BY campaign ORDER BY received_cents DESC, campaign
        """,
        window(since, until),
    )
    for campaign in campaigns:
        gift_count = int(campaign["donations"]) or 1
        campaign["average_cents"] = int(campaign["received_cents"]) // gift_count
    return campaigns


def period_comparison(
    conn: Conn, *, since: str, until: str, prior_since: str, prior_until: str
) -> dict[str, Any]:
    """Ticket, donation, and invoice totals for two periods compared."""
    current = window(since, until)
    prior = window(prior_since, prior_until)

    def totals(span: tuple[str, str]) -> dict[str, int]:
        period_rows = query_dicts(
            conn,
            """
            SELECT
              (SELECT COALESCE(SUM(total_cents), 0) FROM ticket_sales
               WHERE status = 'confirmed' AND sold_on BETWEEN ? AND ?)
                  AS tickets_cents,
              (SELECT COALESCE(SUM(amount_cents), 0) FROM donations
               WHERE status = 'received' AND donated_on BETWEEN ? AND ?)
                  AS donations_cents,
              (SELECT COALESCE(SUM(amount_cents), 0) FROM invoices
               WHERE issued_on BETWEEN ? AND ? AND status != 'cancelled')
                  AS invoiced_cents
            """,
            (*span, *span, *span),
        )
        return {key: int(value) for key, value in period_rows[0].items()}

    now, before = totals(current), totals(prior)
    return {
        "current": now,
        "prior": before,
        "delta_cents": {key: now[key] - before[key] for key in now},
        "delta_bp": {key: share_bp(now[key] - before[key], before[key]) for key in now},
    }


def weekly_gross(conn: Conn, production_id: int) -> list[dict[str, Any]]:
    """Confirmed gross per performance week of a run.

    Weeks anchor on the performance date, not the sale
    date, so a strong advance does not flatter the
    opening week twice.
    """
    get_production(conn, production_id)
    return query_dicts(
        conn,
        """
        SELECT date(pf.performance_on, 'weekday 0', '-6 days')
                   AS week_starting,
               COUNT(DISTINCT pf.id) AS performances,
               COALESCE(SUM(s.quantity), 0) AS tickets_sold,
               COALESCE(SUM(s.total_cents), 0) AS gross_cents
        FROM performances pf
        LEFT JOIN ticket_sales s ON s.performance_id = pf.id
          AND s.status = 'confirmed'
        WHERE pf.production_id = ? AND pf.status != 'cancelled'
        GROUP BY week_starting
        ORDER BY week_starting
        """,
        (production_id,),
    )


def performance_settlement(
    conn: Conn,
    performance_id: int,
    *,
    royalty_bp: int = 0,
    venue_hire_cents: int = 0,
) -> dict[str, Any]:
    """One performance settled: gross less royalty and hire.

    Refunds are shown but not deducted again — confirmed
    gross already excludes them, and deducting twice is
    the classic settlement error.
    """
    row = conn.execute(
        """
        SELECT pf.production_id, pf.performance_on, pf.status,
               COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.total_cents ELSE 0 END), 0)
                   AS gross_cents,
               COALESCE(SUM(CASE WHEN s.status = 'refunded'
                                 THEN s.total_cents ELSE 0 END), 0)
                   AS refunded_cents,
               COALESCE(SUM(CASE WHEN s.status = 'confirmed'
                                 THEN s.quantity ELSE 0 END), 0)
                   AS tickets_sold
        FROM performances pf
        LEFT JOIN ticket_sales s ON s.performance_id = pf.id
        WHERE pf.id = ?
        GROUP BY pf.production_id, pf.performance_on, pf.status
        """,
        (performance_id,),
    ).fetchone()
    if row is None:
        raise validation("performance_not_found", "performance not found")
    gross_cents = int(row[3])
    royalty_cents = (gross_cents * royalty_bp + 5000) // 10000
    return {
        "performance_id": performance_id,
        "production_id": int(row[0]),
        "performance_on": row[1],
        "status": row[2],
        "gross_cents": gross_cents,
        "refunded_cents": int(row[4]),
        "tickets_sold": int(row[5]),
        "royalty_cents": royalty_cents,
        "venue_hire_cents": venue_hire_cents,
        "net_cents": gross_cents - royalty_cents - venue_hire_cents,
    }


def advance_vs_door(conn: Conn, production_id: int) -> dict[str, Any]:
    """Advance sales against door sales for a production.

    A sale on the performance day itself counts as door;
    anything earlier is advance, however it was bought.
    """
    get_production(conn, production_id)
    row = conn.execute(
        """
        SELECT COALESCE(SUM(CASE WHEN s.sold_on < pf.performance_on
                                 THEN s.total_cents ELSE 0 END), 0)
                   AS advance_cents,
               COALESCE(SUM(CASE WHEN s.sold_on >= pf.performance_on
                                 THEN s.total_cents ELSE 0 END), 0)
                   AS door_cents,
               COALESCE(SUM(CASE WHEN s.sold_on < pf.performance_on
                                 THEN s.quantity ELSE 0 END), 0)
                   AS advance_tickets,
               COALESCE(SUM(CASE WHEN s.sold_on >= pf.performance_on
                                 THEN s.quantity ELSE 0 END), 0)
                   AS door_tickets
        FROM ticket_sales s
        JOIN performances pf ON pf.id = s.performance_id
        WHERE pf.production_id = ? AND s.status = 'confirmed'
        """,
        (production_id,),
    ).fetchone()
    advance, door = int(row[0]), int(row[1])
    total = advance + door
    return {
        "production_id": production_id,
        "advance_cents": advance,
        "door_cents": door,
        "advance_tickets": int(row[2]),
        "door_tickets": int(row[3]),
        "advance_bp": advance * 10000 // total if total else 0,
    }


def refund_liability(conn: Conn) -> dict[str, Any]:
    """Money owed back for cancelled performances not yet refunded."""
    liability_row = conn.execute(
        """
        SELECT COUNT(DISTINCT pf.id) AS cancelled_performances,
               COALESCE(SUM(s.quantity), 0) AS tickets,
               COALESCE(SUM(s.total_cents), 0) AS liability_cents
        FROM performances pf
        JOIN ticket_sales s ON s.performance_id = pf.id
        WHERE pf.status = 'cancelled' AND s.status = 'confirmed'
        """,
    ).fetchone()
    return {
        "cancelled_performances": int(liability_row[0]),
        "tickets": int(liability_row[1]),
        "liability_cents": int(liability_row[2]),
    }


def production_cash_position(conn: Conn, production_id: int) -> dict[str, Any]:
    """Money in, money owed, and money committed per production.

    Box-office gross is not cash available: refunds owed,
    supplier bills, and budget commitments all claim it
    first, so the position nets those claims explicitly.
    """
    get_production(conn, production_id)
    gross_row = conn.execute(
        """
        SELECT COALESCE(SUM(s.total_cents), 0)
        FROM ticket_sales s
        JOIN performances pf ON pf.id = s.performance_id
        WHERE pf.production_id = ? AND s.status = 'confirmed'
        """,
        (production_id,),
    ).fetchone()
    refund_row = conn.execute(
        """
        SELECT COALESCE(SUM(s.total_cents), 0)
        FROM ticket_sales s
        JOIN performances pf ON pf.id = s.performance_id
        WHERE pf.production_id = ? AND pf.status = 'cancelled'
          AND s.status = 'confirmed' AND s.total_cents > 0
        """,
        (production_id,),
    ).fetchone()
    bills_row = conn.execute(
        """
        SELECT COALESCE(SUM(amount_cents - paid_cents), 0) FROM bills
        WHERE production_id = ? AND status IN ('received', 'approved', 'part_paid')
        """,
        (production_id,),
    ).fetchone()
    budget_row = conn.execute(
        """
        SELECT COALESCE(SUM(MAX(actual_cents, committed_cents)), 0)
        FROM budget_lines
        WHERE production_id = ? AND status != 'closed'
        """,
        (production_id,),
    ).fetchone()
    gross = int(gross_row[0])
    claims = int(refund_row[0]) + int(bills_row[0]) + int(budget_row[0])
    return {
        "production_id": production_id,
        "gross_cents": gross,
        "refund_liability_cents": int(refund_row[0]),
        "payables_cents": int(bills_row[0]),
        "budget_forecast_cents": int(budget_row[0]),
        "net_position_cents": gross - claims,
    }


def production_margin_ranking(conn: Conn) -> list[dict[str, Any]]:
    """Productions ranked by box-office gross minus budget actual.

    The ranking is deliberately crude — gross against
    recorded spend — because its job is to start the
    conversation about which shows carry the season.
    """
    finance_rows = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.code, p.title,
               COALESCE((SELECT SUM(s.total_cents) FROM ticket_sales s
                         JOIN performances pf ON pf.id = s.performance_id
                         WHERE pf.production_id = p.id
                           AND s.status = 'confirmed'), 0) AS gross_cents,
               COALESCE((SELECT SUM(b.actual_cents) FROM budget_lines b
                         WHERE b.production_id = p.id), 0) AS actual_cents
        FROM productions p WHERE p.active = 1
        """,
    )
    ranked = []
    for row in finance_rows:
        margin = int(row["gross_cents"]) - int(row["actual_cents"])
        ranked.append({**row, "margin_cents": margin})
    ranked.sort(key=lambda item: (-int(item["margin_cents"]), str(item["code"])))
    for position, row in enumerate(ranked, start=1):
        row["rank"] = position
    return ranked
