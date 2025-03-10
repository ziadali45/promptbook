# Wigs and fittings

Wig stock tracks each piece through `in_stock`, `in_use`,
`cleaning`, `repair`, and `retired`. A wig can only move
to `in_use` once it is assigned to a production, and a
wig with scheduled fittings cannot be retired.

```bash
promptbook wigs add --code WIG-COURT --name "Court wig" \
  --style court --colour white --length-cm 45 \
  --cost-cents 850.00
promptbook wigs list --status in_stock
promptbook wigs by-style
```

Fittings bind a wig to a performer, optionally for a
production, with the fitting date, head circumference in
millimetres, and the fitting fee in USD cents. A fitting
moves `scheduled` to `fitted` to `adjusted`; it can only
complete while the wig is in stock or in use, so a piece
sent for cleaning or repair blocks completion loudly
instead of silently passing.

```bash
promptbook wig-fittings add --id 1 --person-id 2 \
  --fitting-on 2027-02-20 --head-circumference-mm 570 \
  --fee-cents 120.00
promptbook wig-fittings status --id 1 --status fitted
promptbook wig-fittings by-production
promptbook analytics wig-readiness
```

The readiness report shows, per production, how many
assigned wigs are wearable against how many are away for
cleaning or repair.
