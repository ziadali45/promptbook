# Troubleshooting

Start with the two probes:

```bash
promptbook --database promptbook.db healthcheck
promptbook --database promptbook.db doctor --as-of 2027-02-15
```

`healthcheck` answers whether the database opens, the
schema is at a known migration, and SQLite integrity
passes. `doctor` lists what needs a human: foreign-key
violations, ageing journal drafts, overdue invoices,
stale waitlist offers, and performances starting soon
that are not on sale yet.

## Common refusals

Every refusal carries a stable error code; see
[Error codes](errors.md) for the catalogue. The ones
operators meet most:

- `period_closed` — a journal entry was posted into a
  closed month. Reopen the period with
  `journals reopen-period`, post the correction, then
  close it again.
- `already_waitlisted` — the buyer already holds a
  waiting or offered place for that performance; offer
  or fulfil the existing entry instead of joining twice.
- `transfer_exceeds_available` — a budget transfer tried
  to move money already committed or spent. Transfer at
  most the uncommitted plan, or raise the source plan.
- `credit_exceeds_outstanding` — a credit note was
  larger than what the customer still owes. Split it or
  record the remainder as a refund through payments.
- `capacity_below_sold` — capacity was cut under seats
  already sold. Refund or exchange the excess sales
  first, then resize.

## Database will not open

Promptbook refuses a symlinked or world-readable
database path and creates the file mode `0600`. Check
ownership and permissions after copying a backup, and
never point two Promptbook processes at one file on a
network filesystem — SQLite locking is local only.

## Backups

Take a checksummed backup before migrations or bulk
imports (see [Import, export, and backup](transfer.md)),
encrypt it before it leaves the machine, and retain it
only as long as the underlying records must be kept.
