"""Table column allowlists: the only identifiers SQL may use."""

from __future__ import annotations

from promptbook.tables_company import TABLES_COMPANY
from promptbook.tables_core import TABLES_CORE
from promptbook.tables_depth import TABLES_DEPTH
from promptbook.tables_season import TABLES_SEASON

# fmt: off
TABLES: dict[str, tuple[str, ...]] = {
    "audit_log": ("id", "actor", "action", "entity", "entity_id",
                  "detail", "created_at"),
    "productions": ("id", "code", "title", "playwright", "status",
                    "opens_on", "closes_on", "notes", "active",
                    "created_at", "updated_at"),
    "people": ("id", "code", "name", "kind", "email", "phone",
               "notes", "active", "created_at", "updated_at"),
    "rehearsals": ("id", "production_id", "rehearsal_on",
                   "starts_at", "ends_at", "venue", "called_by",
                   "focus", "notes", "created_at", "updated_at"),
    "roles": ("id", "production_id", "code", "name", "kind",
              "billing_order", "description", "notes", "active",
              "created_at", "updated_at"),
    "castings": ("id", "role_id", "person_id", "status",
                 "is_cover", "fee_cents", "notes",
                 "created_at", "updated_at"),
    "venues": ("id", "code", "name", "city", "address",
               "capacity", "stage_width_cm", "stage_depth_cm",
               "hire_cost_cents", "contact_name",
               "contact_email", "contact_phone", "access_notes",
               "notes", "active", "created_at", "updated_at"),
    "venue_bookings": ("id", "venue_id", "production_id",
                       "booking_on", "starts_at", "ends_at",
                       "purpose", "status", "notes",
                       "created_at", "updated_at"),
    "venue_blackouts": ("id", "venue_id", "starts_on",
                        "ends_on", "reason", "created_at",
                        "updated_at"),
    "props": ("id", "code", "name", "category", "quantity",
              "condition", "location", "owner",
              "replacement_cost_cents", "notes", "active",
              "created_at", "updated_at"),
    "prop_assignments": ("id", "prop_id", "production_id",
                         "scene", "quantity", "status",
                         "needed_on", "returned_on", "notes",
                         "created_at", "updated_at"),
    "costumes": ("id", "code", "name", "size", "period",
                 "condition", "cleaning_state", "maker",
                 "location", "cost_cents", "notes", "active",
                 "created_at", "updated_at"),
    "costume_fittings": ("id", "costume_id", "person_id",
                         "production_id", "role_id",
                         "fitting_on", "status", "measurements",
                         "alteration_notes", "due_on", "notes",
                         "created_at", "updated_at"),
    "performances": ("id", "production_id", "venue_id",
                     "performance_on", "starts_at", "doors_at",
                     "running_minutes", "interval_minutes",
                     "status", "capacity", "notes",
                     "created_at", "updated_at"),
    "ticket_types": ("id", "performance_id", "code", "name",
                     "price_cents", "allocation", "active",
                     "created_at", "updated_at"),
    "ticket_sales": ("id", "performance_id", "ticket_type_id",
                     "quantity", "unit_price_cents",
                     "total_cents", "channel", "buyer_name",
                     "buyer_email", "status", "sold_on",
                     "notes", "created_at", "updated_at"),
}
TABLES.update(TABLES_COMPANY)
TABLES.update(TABLES_DEPTH)
TABLES.update(TABLES_SEASON)
TABLES.update(TABLES_CORE)
# fmt: on

# Era modules may omit the timestamp pair; every record
# table carries it, so the assembler restores it once
# instead of each allowlist repeating the same two names.
for _table, _columns in list(TABLES.items()):
    if "created_at" not in _columns:
        TABLES[_table] = (*_columns, "created_at", "updated_at")
