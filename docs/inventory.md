# Props and costumes

Props and costumes are physical inventory: condition,
location, and cost in exact USD cents. Props are assigned
to productions; costumes are fitted to people.

```text
promptbook props add --code PROP-SKULL --name Skull \
  --category hand_prop --quantity 2 \
  --location "Props store A" --replacement-cost-cents 45.00
promptbook props assign --id 1 --production-id 1 \
  --scene 5.1 --quantity 2 --needed-on 2027-02-15
promptbook props assignment-status --id 1 --status checked_out
promptbook props readiness --id 1
promptbook costumes add --code COS-CLOAK --name "Black cloak" \
  --size M --period Elizabethan --cost-cents 320.00
promptbook fittings schedule --id 1 --person-id 1 \
  --production-id 1 --fitting-on 2027-02-10
promptbook fittings status --id 1 --status fitted
promptbook fittings plot --id 1
promptbook costumes cleaning-queue
```

## Rules

- Assignment quantity cannot exceed owned quantity minus
  live (reserved or checked-out) assignments.
- Lost, retired, or inactive items cannot be assigned or
  fitted.
- Assignments move reserved to checked-out to returned,
  lost, or damaged; terminal states cannot be revived.
- Fittings move scheduled to fitted, then alterations or
  ready; ready and cancelled are terminal.
- The cleaning queue lists active costumes that are not
  clean, so nothing reaches opening night unwashed.
