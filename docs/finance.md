# Finance

Money is integer USD cents everywhere. Amounts given as decimal
strings are converted exactly; fractional cents are refused.

## Chart of accounts

Accounts have a unique code, a name, and a kind: asset, liability,
equity, income, or expense. Inactive accounts cannot take new
journal lines.

```bash
promptbook accounts add --code 1000 --name Cash --kind asset
promptbook accounts summary
```

## Journals

A journal entry holds one-sided debit or credit lines. Lines can
only be added while the entry is a draft. Posting requires at
least two lines and equal positive debit and credit totals.
Reversing a posted entry creates a mirror entry, posts it, and
marks the original reversed in one transaction.

```bash
promptbook journals add --entry-on 2027-03-01 --memo "Box office"
promptbook journal-lines add --id 1 --account-id 1 --debit-cents 500.00
promptbook journals totals --id 1
promptbook journals status --id 1 --status posted
promptbook journals trial-balance
promptbook journals reverse --id 1 --entry-on 2027-03-02
```

The trial balance counts posted and reversed history only;
draft lines never appear.

## Invoices, bills, payments

Invoices move draft, sent, part_paid, paid. Bills move received,
approved, part_paid, paid, with disputed and cancelled branches.
A payment targets exactly one invoice or bill, must be positive,
and is refused when it would overpay. Recording a payment
updates the parent balance and status atomically.

```bash
promptbook invoices add --code INV-1 --customer School \
  --issued-on 2027-03-01 --due-on 2027-03-31 --amount-cents 1000.00
promptbook invoices status --id 1 --status sent
promptbook payments record --paid-on 2027-03-10 \
  --invoice-id 1 --amount-cents 400.00
promptbook invoices aged --as-of 2027-04-15
promptbook bills aged --as-of 2027-04-15
```

Aged reports list outstanding balances with signed days overdue
against the given date.

## Grants and donors

Grants move draft, applied, awarded, receiving, closed, with
a declined branch. A restricted grant must name its purpose.
Receiving a tranche is refused beyond the awarded amount;
the final tranche closes the grant. The funding summary
splits awarded, received, and outstanding by restriction.

```bash
promptbook grants add --code G-1 --funder "Arts Council" \
  --amount-cents 5000.00 --restricted yes --purpose "youth cast"
promptbook grants status --id 1 --status applied
promptbook grants status --id 1 --status awarded
promptbook grants receive --id 1 --amount-cents 2000.00
promptbook grants summary
```

Donations are recorded against a donor, optionally for one
production and campaign. Refunded donations leave the donor
and campaign totals.

```bash
promptbook donors add --name "Pat Friend"
promptbook donations add --donor-id 1 --donated-on 2027-03-01 \
  --amount-cents 250.00 --campaign spring
promptbook donors totals
promptbook donations campaigns
```

## Reports

The cashflow forecast buckets outstanding invoices and
approved bills by due week; overdue amounts land in the
first week. Production profit and loss sums confirmed
ticket sales, received donations, and received grants
against budget actuals and paid bills.

```bash
promptbook reports cashflow --as-of 2027-03-08 --weeks 8
promptbook reports pnl --id 1
```

## Bank reconciliation

Statement lines carry signed amounts: money in is
positive, money out is negative. Matching ties a line to
the payment, donation, or grant that explains it, and
the signed amounts must agree to the cent, so an invoice
payment never matches a bill payment. A statement closes
only when no unmatched lines remain and the closing
balance follows from the opening balance plus its lines.

```bash
promptbook bank-accounts add --code BANK-MAIN \
  --name Main --opening-cents 1000.00
promptbook bank-statements add --id 1 \
  --period-start 2027-03-01 --period-end 2027-03-31 \
  --opening-cents 1000.00 --closing-cents 1250.00
promptbook bank-lines add --id 1 --line-on 2027-03-05 \
  --description Donation --amount-cents 250.00
promptbook bank-lines match --id 1 \
  --matched-kind donation --matched-id 1
promptbook bank-statements summary --id 1
promptbook bank-statements status --id 1 --status closed
promptbook bank-lines unmatched --as-of 2027-04-01
```
