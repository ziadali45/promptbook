"""Archive-era cross-production analytics reports."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import with_share
from promptbook.store import Conn, query_dicts


def coproduction_recoupment_by_production(
    conn: Conn,
) -> list[dict[str, Any]]:
    """Partner guarantee recoupment for each production."""
    production_agreements = query_dicts(
        conn,
        """
        SELECT p.code AS production_code, p.title AS production_title,
               COUNT(a.id) AS agreements,
               SUM(a.guarantee_cents) AS guarantee_cents,
               SUM(a.recouped_cents) AS recouped_cents,
               SUM(MAX(a.guarantee_cents - a.recouped_cents, 0))
                   AS guarantee_outstanding_cents
        FROM productions p
        JOIN coproduction_agreements a ON a.production_id = p.id
        WHERE a.status != 'closed'
        GROUP BY p.code, p.title
        ORDER BY guarantee_outstanding_cents DESC, production_code
        """,
    )
    return with_share(production_agreements, "recouped_bp", "recouped_cents", "guarantee_cents")


def volunteer_hours_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Worked volunteer minutes and reliability per production."""
    production_shifts = query_dicts(
        conn,
        """
        SELECT COALESCE(p.code, 'unassigned') AS production_code,
               COUNT(s.id) AS shifts,
               SUM(s.status = 'worked') AS worked_shifts,
               SUM(s.status = 'no_show') AS no_shows,
               SUM(CASE WHEN s.status = 'worked'
                        THEN s.minutes ELSE 0 END) AS worked_minutes
        FROM volunteer_shifts s
        LEFT JOIN productions p ON p.id = s.production_id
        WHERE s.status != 'cancelled'
        GROUP BY p.code
        ORDER BY worked_minutes DESC, production_code
        """,
    )
    return with_share(production_shifts, "worked_bp", "worked_shifts", "shifts")


def archive_coverage_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Sealed archive boxes and open loans per production."""
    production_boxes = query_dicts(
        conn,
        """
        SELECT p.code AS production_code, p.title AS production_title,
               COUNT(DISTINCT b.id) AS boxes,
               SUM(b.status = 'sealed') AS sealed_boxes,
               SUM(b.item_count) AS items,
               COUNT(l.id) AS open_loans
        FROM productions p
        JOIN archive_boxes b ON b.production_id = p.id
        LEFT JOIN archive_loans l
               ON l.box_id = b.id AND l.status = 'on_loan'
        WHERE b.status != 'disposed'
        GROUP BY p.code, p.title
        ORDER BY open_loans DESC, production_code
        """,
    )
    return with_share(production_boxes, "sealed_bp", "sealed_boxes", "boxes")


def utility_cost_by_venue(conn: Conn) -> list[dict[str, Any]]:
    """Metered utility cost and disputed readings per venue."""
    venue_costs = query_dicts(
        conn,
        """
        SELECT COALESCE(v.code, 'unassigned') AS venue_code,
               COUNT(DISTINCT m.id) AS meters,
               COUNT(r.id) AS readings,
               SUM(r.usage_units) AS usage_units,
               SUM(r.cost_cents) AS cost_cents,
               SUM(r.status = 'disputed') AS disputed_readings
        FROM utility_meters m
        LEFT JOIN venues v ON v.id = m.venue_id
        LEFT JOIN meter_readings r ON r.meter_id = m.id
        GROUP BY v.code
        ORDER BY cost_cents DESC, venue_code
        """,
    )
    return with_share(venue_costs, "disputed_bp", "disputed_readings", "readings")
