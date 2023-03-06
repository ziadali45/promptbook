"""Table column allowlists: the only identifiers SQL may use."""

from __future__ import annotations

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
}
# fmt: on
