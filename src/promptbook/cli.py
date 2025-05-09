"""Promptbook command line interface."""

from __future__ import annotations

import argparse
from typing import Any

from promptbook import __version__
from promptbook.cli_analytics import ANALYTICS_LEAVES
from promptbook.cli_archive import BOX_LEAVES
from promptbook.cli_archive import LOAN_LEAVES as ARCHIVE_LOAN_LEAVES
from promptbook.cli_assets import (
    BENEFIT_LEAVES,
    KEY_LEAVES,
    LOAN_LEAVES,
    SPONSOR_LEAVES,
    STORED_ITEM_LEAVES,
    UNIT_LEAVES,
)
from promptbook.cli_audience import (
    ACCESS_LEAVES,
    GROUP_LEAVES,
    MAILING_LIST_LEAVES,
    MEMBERSHIP_LEAVES,
    PATRON_LEAVES,
    SUBSCRIPTION_LEAVES,
    SURVEY_LEAVES,
)
from promptbook.cli_bank import BANK_ACCOUNT_LEAVES, BANK_LINE_LEAVES, BANK_STATEMENT_LEAVES
from promptbook.cli_calls import CALL_LEAVES, CALL_REPORT_LEAVES
from promptbook.cli_casting import CASTING_LEAVES, CASTING_REPORT_LEAVES, ROLE_LEAVES
from promptbook.cli_company import (
    AUDITIONEE_LEAVES,
    PAYROLL_RUN_LEAVES,
    PAYSLIP_LEAVES,
    SESSION_LEAVES,
)
from promptbook.cli_coproductions import AGREEMENT_LEAVES, SETTLEMENT_LEAVES
from promptbook.cli_core import register_group, run
from promptbook.cli_core import require_conn as _conn
from promptbook.cli_cover import CLAIM_LEAVES, POLICY_LEAVES, VOUCHER_LEAVES
from promptbook.cli_depth import (
    CHAPERONE_SHIFT_LEAVES,
    COMMISSION_LEAVES,
    INSTALMENT_LEAVES,
    LICENCE_LEAVES,
)
from promptbook.cli_effects import CHECK_LEAVES as EFFECT_CHECK_LEAVES
from promptbook.cli_effects import EFFECT_LEAVES
from promptbook.cli_finance import (
    ACCOUNT_LEAVES,
    BILL_LEAVES,
    BILL_REPORT_LEAVES,
    ENTRY_LEAVES,
    ENTRY_REPORT_LEAVES,
    INVOICE_LEAVES,
    INVOICE_REPORT_LEAVES,
    LINE_LEAVES,
    PAYMENT_LEAVES,
    REPORT_LEAVES,
)
from promptbook.cli_fixed_assets import ASSET_LEAVES as FIXED_ASSET_LEAVES
from promptbook.cli_fixed_assets import ENTRY_LEAVES as DEPRECIATION_LEAVES
from promptbook.cli_fleet import VEHICLE_BOOKING_LEAVES, VEHICLE_LEAVES
from promptbook.cli_front import (
    INCIDENT_LEAVES,
    LOST_LEAVES,
    MERCH_LEAVES,
    MERCH_SALE_LEAVES,
    SHIFT_LEAVES,
)
from promptbook.cli_funding import (
    DONATION_LEAVES,
    DONOR_LEAVES,
    GRANT_LEAVES,
    GRANT_REPORT_LEAVES,
)
from promptbook.cli_gala import EVENT_LEAVES, LOT_LEAVES
from promptbook.cli_governance import BOARD_ACTION_LEAVES, MEETING_LEAVES
from promptbook.cli_inventory import (
    COSTUME_LEAVES,
    FITTING_LEAVES,
    PROP_LEAVES,
    PROP_REPORT_LEAVES,
)
from promptbook.cli_legacies import PLEDGE_LEAVES, RECEIPT_LEAVES
from promptbook.cli_marketing import (
    ASSET_LEAVES,
    CAMPAIGN_LEAVES,
    PRESS_LEAVES,
    SPEND_LEAVES,
)
from promptbook.cli_music import USAGE_LEAVES, WORK_LEAVES
from promptbook.cli_musicians import CALL_LEAVES as MUSICIAN_CALL_LEAVES
from promptbook.cli_musicians import ENGAGEMENT_LEAVES
from promptbook.cli_operations import (
    ENROLMENT_LEAVES,
    MEDIA_ASSET_LEAVES,
    MEDIA_USAGE_LEAVES,
    READER_REPORT_LEAVES,
    SEARCH_LEAVES,
    SUBMISSION_LEAVES,
    WORKSHOP_LEAVES,
)
from promptbook.cli_people import (
    AVAILABILITY_LEAVES,
    CONTACT_LEAVES,
    CONTRACT_LEAVES,
    SKILL_LEAVES,
    TRAINING_LEAVES,
)
from promptbook.cli_permissions import ACTOR_ROLE_LEAVES
from promptbook.cli_planning import (
    ASSIGNMENT_LEAVES,
    BUDGET_LEAVES,
    DECISION_LEAVES,
    MILESTONE_LEAVES,
    READINESS_LEAVES,
    RIGHTS_LEAVES,
    RISK_LEAVES,
)
from promptbook.cli_privacy import REQUEST_LEAVES, STEP_LEAVES
from promptbook.cli_procurement import ORDER_LEAVES, ORDER_LINE_LEAVES
from promptbook.cli_productions import PEOPLE_LEAVES, PRODUCTION_LEAVES, REHEARSAL_LEAVES
from promptbook.cli_rigging import INSPECTION_LEAVES, SYSTEM_LEAVES
from promptbook.cli_scenes import ITEM_LEAVES, ITEM_REPORT_LEAVES, SCENE_LEAVES
from promptbook.cli_seating import HOLD_LEAVES, SECTION_LEAVES
from promptbook.cli_specs import Leaf
from promptbook.cli_surtitles import CUE_LEAVES as SURTITLE_CUE_LEAVES
from promptbook.cli_surtitles import SCRIPT_LEAVES
from promptbook.cli_technical import (
    CHECK_LEAVES,
    CONSUMABLE_LEAVES,
    CUE_LEAVES,
    EQUIPMENT_LEAVES,
    RISK_ASSESSMENT_LEAVES,
    SET_LEAVES,
    SHOW_REPORT_LEAVES,
)
from promptbook.cli_ticketing import (
    PERFORMANCE_LEAVES,
    PERFORMANCE_REPORT_LEAVES,
    TICKET_LEAVES,
    TICKET_REPORT_LEAVES,
)
from promptbook.cli_tours import (
    FREIGHT_LEAVES,
    LEG_LEAVES,
    LODGING_LEAVES,
    PER_DIEM_LEAVES,
    STOP_LEAVES,
    TOUR_LEAVES,
)
from promptbook.cli_transfer import TRANSFER_LEAVES
from promptbook.cli_venues import BOOKING_LEAVES, BOOKING_REPORT_LEAVES, VENUE_LEAVES
from promptbook.cli_volunteers import SHIFT_LEAVES as VOLUNTEER_SHIFT_LEAVES
from promptbook.cli_volunteers import VOLUNTEER_LEAVES
from promptbook.cli_wigs import FITTING_LEAVES as WIG_FITTING_LEAVES
from promptbook.cli_wigs import WIG_LEAVES
from promptbook.health import health_report
from promptbook.observability import metrics_text
from promptbook.store import init_db

# One row per command group: name, help, leaves. The
# subcommand dest is always ``<name>_command``.
_GROUPS: tuple[tuple[str, str, tuple[Leaf, ...]], ...] = (
    ("productions", "production management", PRODUCTION_LEAVES),
    ("people", "people register", PEOPLE_LEAVES),
    ("rehearsals", "rehearsal scheduling", REHEARSAL_LEAVES),
    ("roles", "role register", ROLE_LEAVES),
    ("calls", "rehearsal calls", CALL_LEAVES + CALL_REPORT_LEAVES),
    ("scenes", "scene breakdown", SCENE_LEAVES),
    ("actions", "action items", ITEM_LEAVES + ITEM_REPORT_LEAVES),
    ("castings", "casting assignments", CASTING_LEAVES + CASTING_REPORT_LEAVES),
    ("venues", "venue register", VENUE_LEAVES),
    ("bookings", "venue bookings", BOOKING_LEAVES + BOOKING_REPORT_LEAVES),
    ("props", "prop register", PROP_LEAVES + PROP_REPORT_LEAVES),
    ("costumes", "costume register", COSTUME_LEAVES),
    ("fittings", "costume fittings", FITTING_LEAVES),
    (
        "performances",
        "performance scheduling",
        PERFORMANCE_LEAVES + PERFORMANCE_REPORT_LEAVES,
    ),
    ("tickets", "ticketing and box office", TICKET_LEAVES + TICKET_REPORT_LEAVES),
    ("budgets", "production budgets", BUDGET_LEAVES),
    ("milestones", "production milestones", MILESTONE_LEAVES),
    ("readiness", "readiness checklist", READINESS_LEAVES),
    ("risks", "risk register", RISK_LEAVES),
    ("decisions", "decision log", DECISION_LEAVES),
    ("assignments", "creative assignments", ASSIGNMENT_LEAVES),
    ("rights", "rights licences", RIGHTS_LEAVES),
    ("availability", "people availability", AVAILABILITY_LEAVES),
    ("skills", "person skills", SKILL_LEAVES),
    ("contacts", "emergency contacts", CONTACT_LEAVES),
    ("training", "training records", TRAINING_LEAVES),
    ("contracts", "person contracts", CONTRACT_LEAVES),
    ("tours", "tours", TOUR_LEAVES),
    ("stops", "tour stops", STOP_LEAVES),
    ("travel", "travel legs", LEG_LEAVES),
    ("lodging", "tour accommodation", LODGING_LEAVES),
    ("perdiems", "per diems", PER_DIEM_LEAVES),
    ("freight", "tour freight", FREIGHT_LEAVES),
    ("accounts", "chart of accounts", ACCOUNT_LEAVES),
    ("journals", "journal entries", ENTRY_LEAVES + ENTRY_REPORT_LEAVES),
    ("journal-lines", "journal lines", LINE_LEAVES),
    ("invoices", "invoices", INVOICE_LEAVES + INVOICE_REPORT_LEAVES),
    ("bills", "bills", BILL_LEAVES + BILL_REPORT_LEAVES),
    ("payments", "payments", PAYMENT_LEAVES),
    ("grants", "grants and funding", GRANT_LEAVES + GRANT_REPORT_LEAVES),
    ("donors", "donors", DONOR_LEAVES),
    ("donations", "donations", DONATION_LEAVES),
    ("reports", "finance reports", REPORT_LEAVES),
    ("analytics", "cross-production analytics", ANALYTICS_LEAVES),
    ("bank-accounts", "bank accounts", BANK_ACCOUNT_LEAVES),
    ("bank-statements", "bank statements", BANK_STATEMENT_LEAVES),
    ("bank-lines", "bank statement lines", BANK_LINE_LEAVES),
    ("patrons", "patrons and consent", PATRON_LEAVES),
    ("memberships", "patron memberships", MEMBERSHIP_LEAVES),
    ("group-bookings", "group bookings", GROUP_LEAVES),
    ("access-bookings", "access bookings", ACCESS_LEAVES),
    ("surveys", "audience surveys", SURVEY_LEAVES),
    ("mailing-lists", "mailing lists", MAILING_LIST_LEAVES),
    ("subscriptions", "list subscriptions", SUBSCRIPTION_LEAVES),
    ("usher-shifts", "usher shifts", SHIFT_LEAVES),
    ("house-incidents", "house incidents", INCIDENT_LEAVES),
    ("lost-property", "lost property", LOST_LEAVES),
    ("merchandise", "merchandise", MERCH_LEAVES),
    ("merch-sales", "merchandise sales", MERCH_SALE_LEAVES),
    ("set-pieces", "set pieces", SET_LEAVES),
    ("cues", "cues", CUE_LEAVES),
    ("show-reports", "show reports", SHOW_REPORT_LEAVES),
    ("equipment", "equipment", EQUIPMENT_LEAVES),
    ("safety-checks", "safety checks", CHECK_LEAVES),
    ("consumables", "consumables", CONSUMABLE_LEAVES),
    ("risk-assessments", "risk assessments", RISK_ASSESSMENT_LEAVES),
    ("campaigns", "marketing campaigns", CAMPAIGN_LEAVES),
    ("campaign-spend", "campaign spend", SPEND_LEAVES),
    ("press", "press invitations", PRESS_LEAVES),
    ("assets", "marketing assets", ASSET_LEAVES),
    ("transfer", "import, export, backup, audit", TRANSFER_LEAVES),
    ("actor-roles", "actor roles", ACTOR_ROLE_LEAVES),
    ("audition-sessions", "audition sessions", SESSION_LEAVES),
    ("auditionees", "auditionees", AUDITIONEE_LEAVES),
    ("payroll-runs", "payroll runs", PAYROLL_RUN_LEAVES),
    ("payslip-lines", "payslip lines", PAYSLIP_LEAVES),
    ("gift-vouchers", "gift vouchers", VOUCHER_LEAVES),
    ("insurance-policies", "insurance policies", POLICY_LEAVES),
    ("insurance-claims", "insurance claims", CLAIM_LEAVES),
    ("submissions", "script submissions", SUBMISSION_LEAVES),
    ("reader-reports", "reader reports", READER_REPORT_LEAVES),
    ("workshops", "education workshops", WORKSHOP_LEAVES),
    ("enrolments", "workshop enrolments", ENROLMENT_LEAVES),
    ("storage-units", "storage units", UNIT_LEAVES),
    ("stored-items", "stored items", STORED_ITEM_LEAVES),
    ("access-keys", "access keys", KEY_LEAVES),
    ("key-loans", "key loans", LOAN_LEAVES),
    ("sponsors", "sponsors", SPONSOR_LEAVES),
    ("sponsor-benefits", "sponsor benefits", BENEFIT_LEAVES),
    ("vehicles", "company vehicles", VEHICLE_LEAVES),
    ("vehicle-bookings", "vehicle bookings", VEHICLE_BOOKING_LEAVES),
    ("media-assets", "media assets", MEDIA_ASSET_LEAVES),
    ("media-usages", "media usages", MEDIA_USAGE_LEAVES),
    ("search", "cross-register search", SEARCH_LEAVES),
    ("commissions", "commissioned writing", COMMISSION_LEAVES),
    ("commission-instalments", "commission instalments", INSTALMENT_LEAVES),
    ("young-performer-licences", "young performer licences", LICENCE_LEAVES),
    ("chaperone-shifts", "chaperone shifts", CHAPERONE_SHIFT_LEAVES),
    ("seat-sections", "seat sections", SECTION_LEAVES),
    ("seat-holds", "seat holds", HOLD_LEAVES),
    ("music-works", "music works", WORK_LEAVES),
    ("music-usages", "music usages", USAGE_LEAVES),
    ("purchase-orders", "purchase orders", ORDER_LEAVES),
    ("purchase-order-lines", "purchase order lines", ORDER_LINE_LEAVES),
    ("board-meetings", "board meetings", MEETING_LEAVES),
    ("board-actions", "board actions", BOARD_ACTION_LEAVES),
    ("privacy-requests", "privacy subject requests", REQUEST_LEAVES),
    ("privacy-request-steps", "privacy request steps", STEP_LEAVES),
    ("gala-events", "gala fundraising events", EVENT_LEAVES),
    ("auction-lots", "gala auction lots", LOT_LEAVES),
    ("fixed-assets", "fixed assets", FIXED_ASSET_LEAVES),
    ("depreciation-entries", "depreciation entries", DEPRECIATION_LEAVES),
    ("wigs", "wig stock", WIG_LEAVES),
    ("wig-fittings", "wig fittings", WIG_FITTING_LEAVES),
    ("musician-engagements", "pit musician engagements", ENGAGEMENT_LEAVES),
    ("musician-calls", "musician calls", MUSICIAN_CALL_LEAVES),
    ("special-effects", "special effects", EFFECT_LEAVES),
    ("effect-checks", "effect safety checks", EFFECT_CHECK_LEAVES),
    ("rigging-systems", "rigging systems", SYSTEM_LEAVES),
    ("rigging-inspections", "rigging inspections", INSPECTION_LEAVES),
    ("surtitle-scripts", "surtitle scripts", SCRIPT_LEAVES),
    ("surtitle-cues", "surtitle cues", SURTITLE_CUE_LEAVES),
    ("legacy-pledges", "legacy pledges", PLEDGE_LEAVES),
    ("legacy-receipts", "legacy receipts", RECEIPT_LEAVES),
    ("coproduction-agreements", "coproduction agreements", AGREEMENT_LEAVES),
    ("coproduction-settlements", "coproduction settlements", SETTLEMENT_LEAVES),
    ("volunteers", "volunteers", VOLUNTEER_LEAVES),
    ("volunteer-shifts", "volunteer shifts", VOLUNTEER_SHIFT_LEAVES),
    ("archive-boxes", "archive boxes", BOX_LEAVES),
    ("archive-loans", "archive loans", ARCHIVE_LOAN_LEAVES),
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="promptbook", description="Operations management for theatre companies"
    )
    parser.add_argument("--database", default="promptbook.db", help="SQLite database path")
    subparsers = parser.add_subparsers(dest="command", required=True)
    init_parser = subparsers.add_parser("init", help="initialise the database")
    init_parser.set_defaults(handler=lambda a, c: {"database": a.database, "initialised": True})
    for name in ("healthcheck", "health"):
        health_parser = subparsers.add_parser(name, help="report database health")
        health_parser.set_defaults(handler=lambda a, c: health_report(_conn(c)))
    version_parser = subparsers.add_parser("version", help="print the Promptbook version")
    version_parser.set_defaults(handler=lambda a, c: {"version": __version__})
    metrics_parser = subparsers.add_parser("metrics", help="print Prometheus metrics")
    metrics_parser.set_defaults(handler=lambda a, c: {"metrics": metrics_text()})
    for name, help_text, leaves in _GROUPS:
        register_group(subparsers, name, help_text, f"{name}_command", leaves)
    return parser


def _connect(path: str) -> Any:
    return init_db(path)


def main(argv: list[str] | None = None) -> int:
    return run(argv, build_parser(), _connect)


if __name__ == "__main__":
    raise SystemExit(main())
