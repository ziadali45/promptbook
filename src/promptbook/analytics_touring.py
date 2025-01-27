"""Touring analytics: stops, guarantees, travel, lodging, freight."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import require_limit, share_bp, window, with_total_share
from promptbook.store import Conn, query_dicts


def tour_stop_economics(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Guarantee versus box-office outcome per tour stop."""
    stop_economics = query_dicts(
        conn,
        """
        SELECT t.code AS tour_code, s.id AS stop_id, s.city,
               s.arrives_on, s.departs_on, s.status,
               COALESCE(s.guarantee_cents, 0) AS guarantee_cents,
               COALESCE(s.box_office_cents, 0) AS box_office_cents,
               s.split_bp
        FROM tour_stops s JOIN tours t ON t.id = s.tour_id
        ORDER BY s.arrives_on, t.code LIMIT ?
        """,
        (require_limit(limit),),
    )
    for stop_economic in stop_economics:
        split_share = (
            int(stop_economic["box_office_cents"]) * int(stop_economic["split_bp"]) // 10000
        )
        stop_economic["company_share_cents"] = max(
            int(stop_economic["guarantee_cents"]), split_share
        )
        stop_economic["guarantee_bp"] = share_bp(
            int(stop_economic["guarantee_cents"]),
            int(stop_economic["box_office_cents"]),
        )
    return stop_economics


def travel_cost_by_mode(conn: Conn, *, since: str, until: str) -> list[dict[str, Any]]:
    """Travel leg volume, passengers, and cost per transport mode."""
    travel_start, travel_end = window(since, until)
    travel_modes = query_dicts(
        conn,
        """
        SELECT mode, COUNT(*) AS legs, SUM(passengers) AS passengers,
               COALESCE(SUM(cost_cents), 0) AS cost_cents,
               SUM(status = 'cancelled') AS cancelled_legs
        FROM travel_legs
        WHERE departs_on BETWEEN ? AND ? AND status != 'cancelled'
        GROUP BY mode ORDER BY cost_cents DESC, mode
        """,
        (travel_start, travel_end),
    )
    for travel_mode in travel_modes:
        passenger_heads = int(travel_mode["passengers"]) or 1
        travel_mode["cost_per_passenger_cents"] = (
            int(travel_mode["cost_cents"]) // passenger_heads
        )
    return travel_modes


def lodging_by_stop(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Accommodation rooms, nights, and cost per tour stop."""
    stays = query_dicts(
        conn,
        """
        SELECT s.id AS stop_id, s.city, COUNT(a.id) AS bookings,
               COALESCE(SUM(a.rooms), 0) AS rooms,
               COALESCE(SUM(a.rooms * CAST(
                   julianday(a.checkout_on) - julianday(a.checkin_on)
                   AS INTEGER)), 0) AS room_nights,
               COALESCE(SUM(a.rooms * a.rate_cents * CAST(
                   julianday(a.checkout_on) - julianday(a.checkin_on)
                   AS INTEGER)), 0) AS lodging_cents
        FROM tour_stops s
        LEFT JOIN accommodation a
          ON a.tour_stop_id = s.id AND a.status != 'cancelled'
        GROUP BY s.id, s.city ORDER BY lodging_cents DESC, s.city LIMIT ?
        """,
        (require_limit(limit),),
    )
    for stay in stays:
        nights = int(stay["room_nights"]) or 1
        stay["cost_per_night_cents"] = int(stay["lodging_cents"]) // nights
    return stays


def per_diem_exposure(conn: Conn) -> list[dict[str, Any]]:
    """Accrued per-diem liability per tour, by status."""
    exposure = query_dicts(
        conn,
        """
        SELECT t.code AS tour_code, d.status, COUNT(*) AS allowances,
               COUNT(DISTINCT d.person_id) AS people,
               SUM(d.rate_cents * CAST(
                   julianday(d.ends_on) - julianday(d.starts_on) + 1
                   AS INTEGER)) AS liability_cents
        FROM per_diems d JOIN tours t ON t.id = d.tour_id
        GROUP BY t.code, d.status
        ORDER BY liability_cents DESC, t.code
        """,
    )
    total = sum(int(row["liability_cents"] or 0) for row in exposure)
    for row in exposure:
        row["share_bp"] = share_bp(int(row["liability_cents"] or 0), total)
    return exposure


def freight_exposure(conn: Conn) -> list[dict[str, Any]]:
    """Freight weight and cost per tour and shipment status."""
    freight = query_dicts(
        conn,
        """
        SELECT t.code AS tour_code, f.status, COUNT(*) AS shipments,
               COALESCE(SUM(f.weight_kg), 0) AS weight_kg,
               COALESCE(SUM(f.cost_cents), 0) AS cost_cents,
               COUNT(DISTINCT f.carrier) AS carriers
        FROM freight f JOIN tours t ON t.id = f.tour_id
        GROUP BY t.code, f.status ORDER BY cost_cents DESC, t.code
        """,
    )
    for row in freight:
        weight = int(row["weight_kg"]) or 1
        row["cost_per_kg_cents"] = int(row["cost_cents"]) // weight
    return freight


def tour_gap_days(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Idle days between consecutive stops on each tour."""
    gaps = query_dicts(
        conn,
        """
        SELECT t.code AS tour_code, s.city, s.arrives_on,
               CAST(julianday(s.arrives_on) - julianday(prev.departs_on)
                    AS INTEGER) AS gap_days
        FROM tour_stops s
        JOIN tours t ON t.id = s.tour_id
        JOIN tour_stops prev ON prev.id = (
            SELECT id FROM tour_stops
            WHERE tour_id = s.tour_id AND departs_on < s.arrives_on
            ORDER BY departs_on DESC, id DESC LIMIT 1
        )
        ORDER BY gap_days DESC, t.code, s.arrives_on LIMIT ?
        """,
        (require_limit(limit),),
    )
    for gap in gaps:
        gap["long_gap"] = int(gap["gap_days"]) >= 7
    return gaps


def guarantee_coverage(conn: Conn) -> list[dict[str, Any]]:
    """Tour stops where box office already covers the guarantee."""
    coverage = query_dicts(
        conn,
        """
        SELECT t.code AS tour_code, s.city, s.status,
               s.guarantee_cents, s.box_office_cents, s.split_bp,
               s.box_office_cents - s.guarantee_cents AS headroom_cents
        FROM tour_stops s JOIN tours t ON t.id = s.tour_id
        WHERE s.status IN ('confirmed', 'played')
        ORDER BY headroom_cents, t.code, s.city
        """,
    )
    for stop in coverage:
        stop["covered"] = int(stop["headroom_cents"]) >= 0
        stop["coverage_bp"] = share_bp(int(stop["box_office_cents"]), int(stop["guarantee_cents"]))
    return coverage


def accommodation_night_cost(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Room-nights and spend per tour stop, priciest first."""
    stays = query_dicts(
        conn,
        """
        SELECT s.city, COUNT(*) AS bookings,
               COALESCE(SUM(a.rooms * CAST(
                   julianday(a.checkout_on) - julianday(a.checkin_on)
                   AS INTEGER)), 0) AS room_nights,
               COALESCE(SUM(a.rooms * a.rate_cents * CAST(
                   julianday(a.checkout_on) - julianday(a.checkin_on)
                   AS INTEGER)), 0) AS spend_cents
        FROM accommodation a
        JOIN tour_stops s ON s.id = a.tour_stop_id
        WHERE a.status != 'cancelled'
        GROUP BY s.id, s.city ORDER BY spend_cents DESC, s.city LIMIT ?
        """,
        (require_limit(limit),),
    )
    for stay in stays:
        nights = int(stay["room_nights"]) or 1
        stay["per_night_cents"] = int(stay["spend_cents"]) // nights
    return stays


def freight_by_carrier(conn: Conn) -> list[dict[str, Any]]:
    """Freight weight and cost concentration per carrier."""
    carriers = query_dicts(
        conn,
        """
        SELECT COALESCE(NULLIF(carrier, ''), 'unrecorded') AS carrier,
               COUNT(*) AS shipments,
               COALESCE(SUM(weight_kg), 0) AS weight_kg,
               COALESCE(SUM(cost_cents), 0) AS cost_cents,
               SUM(status = 'in_transit') AS in_transit
        FROM freight
        WHERE status != 'cancelled'
        GROUP BY carrier ORDER BY cost_cents DESC, carrier
        """,
    )
    return with_total_share(carriers, "cost_share_bp", "cost_cents")
