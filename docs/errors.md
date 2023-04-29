# Error codes

Every refusal is JSON on stderr: `{"error": "<code>", "message": "..."}`.
Exit codes: `0` success, `1` conflict/not-found/unhealthy,
`2` validation or usage. Codes are stable; messages may change.

## Validation (exit 2)

Field problems are named after the field: `<field>_required`,
`<field>_invalid`, `<field>_too_long`, `<field>_fractional_cents`
(money must be whole USD cents), plus `unknown_field`,
`field_spec_invalid`, `paging_invalid`, `window_inverted`,
`stale_days_invalid`, `actor_required`, and the date/time
refusals from the time parser.

## Conflict (exit 1)

- Productions: `production_closed`, `production_dates_inverted`,
  `rehearsal_times_inverted`.
- Casting: `casting_exists`, `role_already_cast`,
  `role_inactive`, `person_inactive`.
- Venues: `venue_inactive`, `venue_booking_overlap`,
  `venue_blackout`, `venue_booking_times_inverted`.
- Inventory: `prop_unavailable`, `costume_unavailable`.
- Performances/ticketing: `performance_clash`,
  `doors_after_curtain`, `performance_not_on_sale`,
  `performance_sold_out`, `ticket_type_inactive`,
  `ticket_type_mismatch`, `ticket_allocation_exceeded`.
- Status moves that the lifecycle forbids refuse with a
  transition code naming the entity and both states.

## Not found and store (exit 1)

Missing records refuse as `<entity>_not_found`. Store guards:
`database_not_initialised`, `database_too_new`,
`unknown_table`, `unknown_column`, `insert_empty`,
`update_invalid`. A database file from a newer Promptbook is
never downgraded or rewritten.
