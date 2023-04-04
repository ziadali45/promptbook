# Performances and ticketing

A performance is one production at one venue at one curtain
time. Capacity is snapshotted from the venue when the
performance is scheduled, so later venue edits do not
rewrite a show already on sale.

```text
promptbook performances schedule --id 1 --venue-id 1 \
  --performance-on 2027-03-01 --starts-at 19:30 \
  --doors-at 19:00 --running-minutes 135
promptbook performances status --id 1 --status on_sale
promptbook tickets add-type --id 1 --code STD \
  --name Standard --price-cents 25.00 --allocation 300
promptbook tickets add-type --id 1 --code CONC \
  --name Concession --price-cents 15.00
promptbook tickets sell --id 1 --ticket-type-id 1 \
  --sold-on 2027-02-01 --quantity 4 --buyer-name "Ada"
promptbook tickets by-type --id 1
promptbook tickets box-office --id 1
promptbook tickets sale-status --id 1 --status refunded
```

## Rules

- Performances move scheduled to on-sale, then sold-out,
  cancelled, or completed. Doors cannot follow curtain.
- A venue cannot host two non-cancelled performances at
  the same date and start time.
- Ticket types are unique per performance. Prices are
  exact USD amounts stored as cents; fractional cents are
  refused. Complimentary (`comp`) sales total zero.
- A sale cannot exceed the performance capacity or its
  ticket type allocation, and only on-sale performances
  take sales.
- Refunds, exchanges, and cancellations are status moves,
  never deletions, so the box office can reconcile by
  status and channel.
