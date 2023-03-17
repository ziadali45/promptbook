# Venues

Venues carry capacity and stage dimensions so performances
can snapshot capacity and touring advances can check
whether a set fits.

```text
promptbook venues add --code VEN-GRAND --name "Grand Theatre" \
  --city Northbridge --capacity 450 --stage-width-cm 1200 \
  --stage-depth-cm 900 --hire-cost-cents 1800.00
promptbook venues fitting --min-capacity 400 --min-width-cm 1000
promptbook bookings book --id 1 --booking-on 2027-03-01 \
  --starts-at 18:00 --ends-at 22:00 --purpose performance
promptbook bookings blackout --id 1 --starts-on 2027-04-01 \
  --ends-on 2027-04-10 --reason refurbishment
promptbook bookings between --since 2027-03-01 --until 2027-03-31
promptbook bookings utilisation --since 2027-03-01 \
  --until 2027-03-31
```

## Rules

- A confirmed booking cannot overlap another confirmed
  booking at the same venue on the same date.
- Tentative bookings may overlap; confirming one re-checks
  the window and fails if it now conflicts.
- Bookings inside a blackout are refused.
- A cancelled booking cannot be revived; book again.
- Hire costs are exact USD amounts stored as cents.
