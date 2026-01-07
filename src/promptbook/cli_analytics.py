"""CLI leaves for cross-production analytics reports."""

from __future__ import annotations

from promptbook import (
    analytics_boxoffice,
    analytics_company,
    analytics_operations,
    analytics_people,
    analytics_production,
    analytics_technical,
)
from promptbook.cli_analytics_depth import DEPTH_LEAVES
from promptbook.cli_analytics_groups import (
    COMPANY_LEAVES,
    COVERAGE_LEAVES,
    OPERATIONS_LEAVES,
    PRODUCTION_LEAVES,
    SALES_LEAVES,
)
from promptbook.cli_core import list_result
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_report_leaves import (
    as_of_report_leaf,
    plain_report_leaf,
    report_leaves,
    window_report_leaf,
)
from promptbook.cli_specs import ID, Leaf, args_with, defaulted

# fmt: off
ANALYTICS_LEAVES: tuple[Leaf, ...] = (
    *SALES_LEAVES,
    *report_leaves((
        (plain_report_leaf, "cues", "cue readiness by production and kind",
         analytics_technical.cue_readiness,
         ("production_id", "title", "kind", "cues", "ready_cues", "draft_cues", "ready_bp")),
    )),
    *PRODUCTION_LEAVES,
    (
        "attendance",
        "rehearsal attendance by person",
        lambda a, c: list_result(
            analytics_people.attendance_by_person(
                _conn(c), since=a.since, until=a.until, limit=defaulted(a.limit, 50)
            ),
            ("person_id", "name", "calls", "attended", "absent", "attendance_bp"),
        ),
        args_with(
            (("since", "text", None), ("until", "text", None), ("limit", "int", None)),
            required=("since", "until"),
        ),
    ),
    (
        "sellout",
        "projected sellout for a performance",
        lambda a, c: analytics_boxoffice.sellout_forecast(_conn(c), a.id, as_of=a.as_of),
        args_with((("as_of", "text", None),), ID, required=("id", "as_of")),
    ),
    (
        "budget-forecast",
        "projected final budget for a production",
        lambda a, c: analytics_production.budget_forecast(_conn(c), a.id, as_of=a.as_of),
        args_with((("as_of", "text", None),), ID, required=("id", "as_of")),
    ),
    *report_leaves((
        (window_report_leaf, "audit", "audit activity by actor and entity",
         analytics_operations.audit_by_actor,
         ("actor", "entity", "events", "records_touched", "event_share_bp")),
    )),
    (
        "dashboard",
        "one-screen company snapshot",
        lambda a, c: analytics_operations.company_dashboard(_conn(c), as_of=a.as_of),
        args_with((("as_of", "text", None),), required=("as_of",)),
    ),
    *report_leaves((
        (window_report_leaf, "weekday-demand", "seats sold by performance weekday",
         analytics_boxoffice.weekday_demand,
         ("weekday", "performances", "seats_sold", "revenue_cents", "seats_per_show")),
        (as_of_report_leaf, "vehicle-fleet", "fleet bookings and distance by kind",
         analytics_company.vehicle_fleet,
         ("kind", "vehicles", "bookings", "out_now", "distance_km", "insurance_lapsed")),
        (as_of_report_leaf, "media-rights-risk", "media assets by rights state",
         lambda conn, as_of: [analytics_company.media_rights_risk(conn, as_of=as_of)],
         ("assets", "cleared", "retired", "lapsed", "expiring_soon", "lapsed_bp")),
    )),
    *COVERAGE_LEAVES,
    *OPERATIONS_LEAVES,
    *COMPANY_LEAVES,
    *DEPTH_LEAVES,
)
# fmt: on
