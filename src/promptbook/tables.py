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
}
# fmt: on
