"""Column allowlists for core-depth tables.

Timestamp columns are restored by the assembler in
``tables.py``, so entries here omit them.
"""

from __future__ import annotations

# fmt: off
TABLES_CORE: dict[str, tuple[str, ...]] = {
    "ticket_waitlist": ("id", "performance_id", "buyer_name",
                        "buyer_email", "quantity", "status",
                        "joined_on", "offered_on", "notes"),
    "budget_transfers": ("id", "production_id", "from_line_id",
                         "to_line_id", "amount_cents", "reason",
                         "transferred_on", "approved_by", "notes"),
    "credit_notes": ("id", "invoice_id", "amount_cents",
                     "reason", "issued_on", "status", "notes"),
    "period_closes": ("id", "period", "closed_by", "closed_on",
                      "status", "notes"),
    "house_reports": ("id", "performance_id", "house_count",
                     "curtain_delay_minutes", "incidents",
                     "reported_by", "reported_on", "status", "notes"),
    "cast_changes": ("id", "performance_id", "role_id",
                     "person_id", "reason", "announced_on",
                     "status", "notes"),
    "box_office_floats": ("id", "performance_id",
                          "opening_float_cents", "cash_takings_cents",
                          "counted_cents", "counted_by", "counted_on",
                          "status", "notes"),
    "director_notes": ("id", "rehearsal_id", "person_id", "note",
                       "priority", "status", "addressed_on", "notes"),
    "petty_cash_entries": ("id", "production_id", "spent_on",
                           "category", "amount_cents", "receipt_ref",
                           "spent_by", "status", "notes"),
    "expense_claims": ("id", "person_id", "production_id",
                       "submitted_on", "category", "amount_cents",
                       "receipt_ref", "status", "decided_on", "notes"),
    "programme_prints": ("id", "performance_id", "printed_count",
                         "distributed_count", "unit_cost_cents",
                         "printed_on", "status", "notes"),
    "bank_deposits": ("id", "performance_id", "amount_cents",
                      "deposited_on", "reference", "deposited_by",
                      "status", "notes"),
    "card_settlements": ("id", "performance_id", "gross_cents",
                         "fees_cents", "net_cents", "settled_on",
                         "reference", "status", "notes"),
    "costume_laundry": ("id", "costume_id", "sent_on",
                        "returned_on", "cost_cents", "cleaner",
                        "status", "notes"),
    "prop_repairs": ("id", "prop_id", "reported_on", "fault",
                     "repaired_on", "cost_cents", "repairer",
                     "status", "notes"),
    "script_versions": ("id", "production_id", "version_label",
                        "issued_on", "page_count", "change_summary",
                        "status", "notes"),
    "design_approvals": ("id", "production_id", "area",
                         "approved_by", "approved_on",
                         "budget_cents", "status", "notes"),
    "interval_orders": ("id", "performance_id", "customer",
                        "items", "total_cents", "status", "notes"),
}
# fmt: on
