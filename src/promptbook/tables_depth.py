"""Column allowlists for depth-era tables, split from tables."""

from __future__ import annotations

# fmt: off
TABLES_DEPTH: dict[str, tuple[str, ...]] = {
    "board_meetings": ("id", "code", "title", "meeting_on",
                       "chair", "quorum_required",
                       "attendees_count", "status", "notes",
                       "created_at", "updated_at"),
    "board_actions": ("id", "meeting_id", "owner", "action",
                      "due_on", "completed_on", "status",
                      "notes", "created_at", "updated_at"),
    "privacy_requests": ("id", "code", "subject_name", "kind",
                         "owner", "identity_verified",
                         "received_on", "due_on", "completed_on",
                         "outcome_reason", "status", "notes",
                         "created_at", "updated_at"),
    "privacy_request_steps": ("id", "request_id", "label",
                              "owner", "due_on", "completed_on",
                              "status", "notes", "created_at",
                              "updated_at"),
    "gala_events": ("id", "code", "title", "venue_id",
                    "production_id", "event_on", "target_cents",
                    "raised_cents", "status", "notes",
                    "created_at", "updated_at"),
    "auction_lots": ("id", "event_id", "donor", "title",
                     "reserve_cents", "winning_bid_cents",
                     "winner", "status", "notes",
                     "created_at", "updated_at"),
    "fixed_assets": ("id", "code", "name", "category",
                     "location", "production_id", "acquired_on",
                     "cost_cents", "residual_cents",
                     "useful_life_months", "accumulated_cents",
                     "disposed_on", "status", "notes",
                     "created_at", "updated_at"),
    "depreciation_entries": ("id", "asset_id", "period_on",
                             "amount_cents", "method", "status",
                             "notes", "created_at", "updated_at"),
}
# fmt: on
