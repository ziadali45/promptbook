# Production archive

Prompt copies, programmes, and production paperwork go into
archive boxes tied to a production, so researchers can find
and borrow material without it leaving the record.

## Boxes

Pack a box with a code, label, location, and counted contents:

```bash
promptbook archive-boxes add --code ARC-HAMLET-1 \
  --label "Hamlet prompt copies" --location "Store A" \
  --item-count 24
```

A box seals only once its contents are counted, so a sealed
box always says how much is inside. Disposal is final, and a
box out on loan cannot be disposed of until it comes back.

```bash
promptbook archive-boxes status 1 --status sealed
promptbook archive-boxes by-location
```

## Loans

Loans record the borrower and the loan and due dates. Return
through the return action so the return date stamps:

```bash
promptbook archive-loans add 1 --borrower "Researcher One" \
  --loaned-on 2027-04-01 --due-on 2027-05-01
promptbook archive-loans return 1 --returned-on 2027-04-20
promptbook archive-loans by-borrower
```

A loan marked lost can still return when the box turns up;
the return date records when it actually came back. A disposed
box cannot be loaned again.

## Reporting

`promptbook analytics archive-coverage` reports sealed boxes,
item totals, and open loans per production, so gaps in the
archive are visible before a revival needs the material.
