# Analytics

Cross-production reports live under `promptbook analytics`.
Every report prints JSON as `{total, items}`. Shares are
reported in basis points (`fill_bp: 7500` means 75%), money
stays in exact USD cents, and invalid windows, limits, or
thresholds are refused with a stable error code and exit 2
instead of being clamped.

## Box office

```text
promptbook analytics capacity --since 2027-03-01 --until 2027-03-31
promptbook analytics sales-channels --since 2027-03-01 --until 2027-03-31
```

`capacity` compares seats offered with confirmed seats sold
per production; cancelled performances are excluded.
`sales-channels` splits confirmed revenue and refunds by
channel so a channel that sells well but refunds heavily is
visible in one row.

## Production health

```text
promptbook analytics readiness
promptbook analytics milestones --as-of 2027-03-15
promptbook analytics budget-burn
promptbook analytics risk-exposure
```

Readiness counts ready and waived items as done and surfaces
blocked items first. Milestone health separates reached,
missed, and overdue-pending work. Budget burn compares
actual spend with the planned total, and risk exposure sums
likelihood times impact over open risks only.
