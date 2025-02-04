"""Inventory analytics: props, costumes, fittings, shortages."""

from __future__ import annotations

from typing import Any

from promptbook.analytics_common import (
    as_of_date,
    require_limit,
    share_bp,
    with_share,
    with_total_share,
)
from promptbook.store import Conn, query_dicts


def prop_utilisation(conn: Conn) -> list[dict[str, Any]]:
    """Owned versus committed prop quantity per category."""
    prop_categories = query_dicts(
        conn,
        """
        SELECT p.category, COUNT(DISTINCT p.id) AS prop_kinds,
               SUM(p.quantity) AS owned,
               COALESCE(SUM(live.quantity), 0) AS committed,
               SUM(p.condition IN ('damaged', 'lost')) AS unavailable_kinds
        FROM props p
        LEFT JOIN (
            SELECT prop_id, SUM(quantity) AS quantity
            FROM prop_assignments
            WHERE status IN ('reserved', 'checked_out')
            GROUP BY prop_id
        ) live ON live.prop_id = p.id
        WHERE p.active = 1
        GROUP BY p.category ORDER BY committed DESC, p.category
        """,
    )
    for prop_category in prop_categories:
        prop_category["utilisation_bp"] = share_bp(
            int(prop_category["committed"]), int(prop_category["owned"])
        )
        prop_category["free"] = int(prop_category["owned"]) - int(
            prop_category["committed"]
        )
    return prop_categories


def costume_cleaning_pipeline(conn: Conn) -> list[dict[str, Any]]:
    """Costume counts per cleaning state, with value tied up in laundry."""
    cleaning_states = query_dicts(
        conn,
        """
        SELECT cleaning_state, COUNT(*) AS costumes,
               COALESCE(SUM(cost_cents), 0) AS value_cents,
               SUM(condition IN ('damaged', 'lost')) AS unavailable
        FROM costumes WHERE active = 1
        GROUP BY cleaning_state ORDER BY costumes DESC, cleaning_state
        """,
    )
    return with_total_share(cleaning_states, "costume_share_bp", "costumes")


def fitting_pipeline(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Costume fitting status counts per production, overdue exposed."""
    fitting_day = as_of_date(as_of)
    fitting_productions = query_dicts(
        conn,
        """
        SELECT p.id AS production_id, p.title, COUNT(f.id) AS fittings,
               COALESCE(SUM(f.status = 'ready'), 0) AS ready,
               COALESCE(SUM(f.status = 'alterations'), 0) AS alterations,
               COALESCE(SUM(f.due_on IS NOT NULL AND f.due_on < ?
                            AND f.status != 'ready'), 0) AS overdue
        FROM productions p
        LEFT JOIN costume_fittings f ON f.production_id = p.id
        WHERE p.active = 1 AND p.status != 'closed'
        GROUP BY p.id, p.title ORDER BY overdue DESC, p.title
        """,
        (fitting_day,),
    )
    for fitting_production in fitting_productions:
        fitting_production["ready_bp"] = share_bp(
            int(fitting_production["ready"]), int(fitting_production["fittings"])
        )
    return fitting_productions


def costume_value_by_period(conn: Conn) -> list[dict[str, Any]]:
    """Costume stock value and condition mix per period label."""
    period_values = query_dicts(
        conn,
        """
        SELECT period, COUNT(*) AS costumes,
               COALESCE(SUM(cost_cents), 0) AS value_cents,
               COALESCE(ROUND(AVG(cost_cents)), 0) AS mean_cost_cents,
               SUM(condition = 'good') AS good_condition
        FROM costumes WHERE active = 1
        GROUP BY period ORDER BY value_cents DESC, period
        """,
    )
    period_total = sum(int(period_value["value_cents"]) for period_value in period_values)
    for period_value in period_values:
        period_value["value_share_bp"] = share_bp(
            int(period_value["value_cents"]), period_total
        )
    return period_values


def prop_shortage_by_production(conn: Conn) -> list[dict[str, Any]]:
    """Reserved prop quantity against owned stock, per production."""
    production_shortages = query_dicts(
        conn,
        """
        SELECT p.title, COUNT(a.id) AS assignments,
               SUM(a.quantity) AS reserved,
               SUM(CASE WHEN a.quantity > props.quantity
                        THEN a.quantity - props.quantity ELSE 0 END)
                   AS over_reserved,
               SUM(a.status = 'checked_out') AS checked_out
        FROM prop_assignments a
        JOIN productions p ON p.id = a.production_id
        JOIN props ON props.id = a.prop_id
        WHERE a.status IN ('reserved', 'checked_out')
        GROUP BY p.title ORDER BY over_reserved DESC, p.title
        """,
    )
    for production_shortage in production_shortages:
        production_shortage["shortage_bp"] = share_bp(
            int(production_shortage["over_reserved"]),
            int(production_shortage["reserved"]),
        )
    return production_shortages


def prop_condition_value(conn: Conn) -> list[dict[str, Any]]:
    """Replacement value at risk per prop condition."""
    condition_values = query_dicts(
        conn,
        """
        SELECT condition, COUNT(*) AS prop_kinds, SUM(quantity) AS items,
               COALESCE(SUM(quantity * replacement_cost_cents), 0)
                   AS replacement_cents
        FROM props WHERE active = 1
        GROUP BY condition ORDER BY replacement_cents DESC, condition
        """,
    )
    condition_total = sum(
        int(condition_value["replacement_cents"]) for condition_value in condition_values
    )
    for condition_value in condition_values:
        condition_value["value_share_bp"] = share_bp(
            int(condition_value["replacement_cents"]), condition_total
        )
    return condition_values


def prop_location_value(conn: Conn, *, limit: int = 50) -> list[dict[str, Any]]:
    """Where prop value physically sits, by storage location."""
    locations = query_dicts(
        conn,
        """
        SELECT COALESCE(NULLIF(location, ''), 'unrecorded') AS location,
               COUNT(*) AS prop_kinds, SUM(quantity) AS items,
               COALESCE(SUM(quantity * replacement_cost_cents), 0)
                   AS replacement_cents
        FROM props WHERE active = 1
        GROUP BY location ORDER BY replacement_cents DESC, location
        LIMIT ?
        """,
        (require_limit(limit),),
    )
    grand = sum(int(place["replacement_cents"]) for place in locations)
    for place in locations:
        place["value_share_bp"] = share_bp(int(place["replacement_cents"]), grand)
    return locations


def costume_condition_value(conn: Conn) -> list[dict[str, Any]]:
    """Costume stock value grouped by condition."""
    wardrobe = query_dicts(
        conn,
        """
        SELECT condition, COUNT(*) AS costumes,
               COALESCE(SUM(cost_cents), 0) AS value_cents,
               SUM(cleaning_state != 'clean') AS awaiting_cleaning
        FROM costumes WHERE active = 1
        GROUP BY condition ORDER BY value_cents DESC, condition
        """,
    )
    wardrobe_total = sum(int(row["value_cents"]) for row in wardrobe)
    for row in wardrobe:
        row["value_share_bp"] = share_bp(int(row["value_cents"]), wardrobe_total)
    return wardrobe


def fitting_due_pressure(conn: Conn, *, as_of: str) -> list[dict[str, Any]]:
    """Open fittings by production, overdue alterations flagged."""
    pressure_day = as_of_date(as_of)
    fitting_pressures = query_dicts(
        conn,
        """
        SELECT p.title, COUNT(*) AS open_fittings,
               SUM(f.status = 'alterations') AS in_alterations,
               SUM(f.due_on IS NOT NULL AND f.due_on < ?) AS overdue,
               MIN(f.due_on) AS next_due
        FROM costume_fittings f
        JOIN productions p ON p.id = f.production_id
        WHERE f.status IN ('scheduled', 'fitted', 'alterations')
        GROUP BY p.id, p.title ORDER BY overdue DESC, p.title
        """,
        (pressure_day,),
    )
    return with_share(fitting_pressures, "overdue_bp", "overdue", "open_fittings")
