"""Season analytics: wigs, musicians, and later families."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import as_of_date, with_share
from promptbook.store import Conn, query_dicts


def wig_readiness_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Wearable share of wigs assigned to each production."""
    production_wigs = query_dicts(
        conn,
        """
        SELECT p.code AS production_code, p.title AS production_title,
               COUNT(w.id) AS wigs,
               SUM(w.status IN ('in_stock', 'in_use')) AS wearable,
               SUM(w.status IN ('cleaning', 'repair')) AS unavailable,
               SUM(w.cost_cents) AS cost_cents
        FROM productions p
        JOIN wig_stock w ON w.production_id = p.id
        WHERE w.status != 'retired'
        GROUP BY p.code, p.title
        ORDER BY unavailable DESC, production_code
        """,
    )
    return with_share(production_wigs, "wearable_bp", "wearable", "wigs")


def musician_exposure_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Confirmed musician fee exposure for each production."""
    production_players = query_dicts(
        conn,
        """
        SELECT p.code AS production_code, p.title AS production_title,
               COUNT(e.id) AS engagements,
               COUNT(DISTINCT e.person_id) AS players,
               SUM(e.fee_cents) AS fee_cents,
               SUM(e.paid_cents) AS paid_cents,
               SUM(e.fee_cents - e.paid_cents) AS outstanding_cents
        FROM productions p
        JOIN musician_engagements e ON e.production_id = p.id
        WHERE e.status IN ('confirmed', 'completed')
        GROUP BY p.code, p.title
        ORDER BY outstanding_cents DESC, production_code
        """,
    )
    return with_share(production_players, "paid_bp", "paid_cents", "fee_cents")


def effect_risk_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Approved effects without a passed check, per production."""
    production_effects = query_dicts(
        conn,
        """
        SELECT p.code AS production_code, p.title AS production_title,
               COUNT(e.id) AS effects,
               SUM(e.status = 'approved') AS approved,
               SUM(e.status = 'approved' AND NOT EXISTS (
                   SELECT 1 FROM effect_checks c
                   WHERE c.effect_id = e.id
                     AND c.status = 'completed'
                     AND c.result = 'passed'
               )) AS unchecked_approved,
               SUM(e.spent_cents) AS spent_cents
        FROM productions p
        JOIN special_effects e ON e.production_id = p.id
        WHERE e.status != 'retired'
        GROUP BY p.code, p.title
        ORDER BY unchecked_approved DESC, production_code
        """,
    )
    return with_share(production_effects, "unchecked_bp", "unchecked_approved", "approved")


def rigging_due_by_venue(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Rigging inspections due or overdue at each venue."""
    rigging_day = as_of_date(as_of)
    venue_systems = query_dicts(
        conn,
        """
        SELECT COALESCE(v.code, 'unassigned') AS venue_code,
               COUNT(s.id) AS systems,
               SUM(s.status = 'in_service') AS in_service,
               SUM(s.next_inspection_on IS NOT NULL
                   AND s.next_inspection_on < ?) AS overdue,
               MIN(s.next_inspection_on) AS earliest_due_on
        FROM rigging_systems s
        LEFT JOIN venues v ON v.id = s.venue_id
        WHERE s.status != 'decommissioned'
        GROUP BY v.code
        ORDER BY overdue DESC, venue_code
        """,
        (rigging_day,),
    )
    return with_share(venue_systems, "overdue_bp", "overdue", "systems")


def surtitle_coverage_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Ready surtitle languages and cues for each production."""
    production_scripts = query_dicts(
        conn,
        """
        SELECT p.code AS production_code, p.title AS production_title,
               COUNT(s.id) AS scripts,
               COUNT(DISTINCT s.language) AS languages,
               SUM(s.status IN ('ready', 'in_use')) AS ready_scripts,
               SUM(s.cue_count) AS cues
        FROM productions p
        JOIN surtitle_scripts s ON s.production_id = p.id
        WHERE s.status != 'archived'
        GROUP BY p.code, p.title
        ORDER BY ready_scripts DESC, production_code
        """,
    )
    return with_share(production_scripts, "ready_bp", "ready_scripts", "scripts")


def legacy_pipeline(conn: Conn) -> list[dict[str, Any]]:
    """Legacy pipeline value still outstanding by status."""
    pipeline_rows = query_dicts(
        conn,
        """
        SELECT status, COUNT(*) AS pledges,
               SUM(estimated_cents) AS estimated_cents,
               SUM(received_cents) AS received_cents,
               SUM(estimated_cents - received_cents) AS outstanding_cents
        FROM legacy_pledges
        WHERE status != 'closed'
        GROUP BY status
        ORDER BY outstanding_cents DESC, status
        """,
    )
    return with_share(pipeline_rows, "received_bp", "received_cents", "estimated_cents")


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
