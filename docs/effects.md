# Special effects

An effect is planned with its kind, production, licensed
operator, licence expiry, and unit cost in USD cents.
Approval requires a named operator. Firing is a separate
action: it requires the effect to be approved, the
licence to be unexpired on the firing date, and a
completed passed safety check on or before that date.
Each firing increments the count and adds the unit cost
to the spent total in the same transaction.

```bash
promptbook special-effects add --code FX-FLASH \
  --name "Flash pot" --kind pyro \
  --operator-name "Pat Pyro" \
  --licence-expires-on 2027-12-31 --unit-cost-cents 45.00
promptbook effect-checks add --id 1 \
  --checker "Sam Safety" --checked-on 2027-02-28 \
  --result passed --exclusion-metres 6
promptbook effect-checks status --id 1 --status completed
promptbook special-effects status --id 1 --status approved
promptbook special-effects fire --id 1 --fired-on 2027-03-01
promptbook special-effects by-kind
promptbook effect-checks by-result
promptbook analytics effect-risk
```

A check cannot complete while its result is still
pending, and an effect with scheduled checks cannot be
retired. The risk report lists approved effects that
have no passed check, per production.
