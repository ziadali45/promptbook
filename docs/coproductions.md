# Co-productions

An agreement fixes the partner, the partner share of
gross in basis points, and any guarantee in USD cents.
Signing requires a non-zero share. Recording a
settlement computes the partner share from the gross
and moves the recouped total in the same transaction;
reversing a settlement unwinds it.

```bash
promptbook coproduction-agreements add --code COP-HAMLET \
  --production-id 1 --partner "Partner Theatre" \
  --share-bp 2500 --guarantee-cents 10000.00
promptbook coproduction-agreements status --id 1 \
  --status signed
promptbook coproduction-settlements add --id 1 \
  --settled-on 2027-04-01 --gross-cents 20000.00
promptbook coproduction-agreements by-partner
promptbook coproduction-settlements by-year
promptbook analytics coproduction-recoupment
```

An agreement with an outstanding guarantee and no
recorded settlement cannot be closed. The recoupment
report shows guarantee, recouped, and outstanding
amounts per production.
