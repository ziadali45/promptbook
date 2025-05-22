# Utility meters

Electricity, gas, water, and heating meters are tracked per
venue so running costs land in the same record as the rest
of the building's operations.

## Meters

Install a meter with its kind, unit, and supplier account:

```bash
promptbook utility-meters add --code MTR-STAGE-ELEC \
  --kind electricity --unit kWh --supplier "City Power" \
  --account-reference ACC-100
```

A meter retires only when no reading is disputed, so a
billing argument is never closed by removing the meter.

## Readings

Record a reading with its date and value; usage is derived
from the previous reading, and a rollback or out-of-order
date is refused instead of booking negative usage:

```bash
promptbook meter-readings add --id 1 --read-on 2027-01-31 \
  --reading-value 1200 --cost-cents 180.00
promptbook meter-readings by-supplier
```

A disputed reading blocks retirement until it settles; the
settlement keeps the original value and cost for audit.

## Reporting

`promptbook analytics utility-cost` reports readings, usage,
cost, and the disputed share per venue, so a venue whose
bills keep being argued about is visible at a glance.
