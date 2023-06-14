# People depth: availability, skills, contracts

## Availability

Availability windows are `available`, `unavailable`, or
`preferred_off` over a date range. Windows of the same
kind cannot overlap for one person.

```bash
promptbook availability add --id 2 --kind unavailable \
  --starts-on 2027-02-10 --ends-on 2027-02-12
promptbook availability unavailable --on 2027-02-11
promptbook availability conflicts --id 2
```

The conflicts report lists rehearsal calls that fall
inside an unavailable window, so a clash is found before
the call sheet goes out.

## Skills, contacts, training

```bash
promptbook skills add --id 2 --skill "stage combat" --level expert
promptbook skills holders --skill "stage combat"
promptbook contacts add --id 2 --name Mum --phone 555-1 \
  --is-primary yes
promptbook training add --id 2 --course "First aid" \
  --completed-on 2026-03-01 --expires-on 2027-03-01
promptbook training expiring --as-of 2027-02-01 --within-days 60
```

Only one emergency contact is primary per person; adding
a new primary demotes the old one in the same write.
Training expiry reports include already-expired records
for active people.

## Contracts

Contracts bind a person to a production, or to the
company when no production is named. Kinds are session,
weekly, buyout, royalty share, and volunteer; fees are
exact USD cents. A contract moves `draft -> signed ->
active -> completed`, or is cancelled.

```bash
promptbook contracts add --id 2 --production-id 1 \
  --kind weekly --fee-cents 900.00 --starts-on 2027-02-01
promptbook contracts status --id 1 --status signed
promptbook contracts production --id 1
```
