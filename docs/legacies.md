# Legacy pledges

A legacy pledge records the donor estate, estimated
value in USD cents, solicitor, and pipeline status:
`pledged`, `notified`, `probate`, `received`, `closed`.
Receipts can only be recorded after notification, and a
receipt that would take the received total past the
estimate is refused until the estimate is revised.

```bash
promptbook legacy-pledges add --code LEG-ESTATE \
  --donor-name "Estate of Edith Example" \
  --estimated-cents 50000.00 --pledged-on 2026-11-01
promptbook legacy-pledges status --id 1 --status notified
promptbook legacy-pledges status --id 1 --status probate
promptbook legacy-receipts add --id 1 \
  --received-on 2027-02-01 --amount-cents 10000.00 \
  --estate-reference EST-2027-1
promptbook legacy-pledges by-status
promptbook legacy-receipts by-year
promptbook analytics legacy-pipeline
```

Recording a receipt moves the pledge received total in
the same transaction; reversing a receipt unwinds it.
A pledge in probate with no receipt cannot be closed,
and `received` requires money actually recorded.
