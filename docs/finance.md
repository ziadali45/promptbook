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
