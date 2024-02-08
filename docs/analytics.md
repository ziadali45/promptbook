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

## Finance and audience

```text
promptbook analytics receivables --as-of 2027-03-15
promptbook analytics payables --as-of 2027-03-15
promptbook analytics memberships --as-of 2027-03-15
```

Receivables and payables group outstanding balances by
customer and supplier, with the overdue share in basis
points and disputed bills counted separately. Memberships
shows active tiers on a date, fee income, and how many
memberships expire within thirty days.

## People, touring, inventory, marketing

```text
promptbook analytics contract-fees
promptbook analytics tour-stops
promptbook analytics props
promptbook analytics campaigns
promptbook analytics cues
```

Contract fees rank signed and active fee exposure by
person. Tour stops compare the guarantee with the
box-office split and report whichever pays the company
more. Props compares owned quantity with live assignments.
Campaigns compare spend with attributed revenue against
the budget. Cues reports checked cues per production and
kind, so draft cues cannot hide inside a total.
