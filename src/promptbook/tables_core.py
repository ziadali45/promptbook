"""Column allowlists for core-depth tables."""

from __future__ import annotations

# fmt: off
TABLES_CORE: dict[str, tuple[str, ...]] = {
    "ticket_waitlist": ("id", "performance_id", "buyer_name",
                        "buyer_email", "quantity", "status",
                        "joined_on", "offered_on", "notes",
                        "created_at", "updated_at"),
}
# fmt: on
