# Audience and front of house

Patrons carry explicit per-channel consent, defaulting to
no. A patron only appears on a mailing export, or can
subscribe to a mailing list, for a channel they opted
into; withdrawing consent is an ordinary update.

```bash
promptbook patrons add --code PAT-ADA --name Ada \
  --email ada@example.org --consent-email yes
promptbook patrons mailing --channel email
promptbook memberships add --id 1 --starts-on 2027-01-01 \
  --ends-on 2027-12-31 --tier friend --fee-cents 50.00
promptbook memberships expiring --as-of 2027-12-01 --days 45
```

Group bookings need at least eight seats and, with access
bookings and confirmed ticket sales, cannot exceed the
performance capacity snapshot. Companion seats cannot
outnumber access seats.

```bash
promptbook group-bookings add --id 1 --organiser School \
  --seats 16 --deposit-cents 100.00
promptbook access-bookings add --id 1 --kind wheelchair \
  --seats 2 --companion-seats 2
promptbook group-bookings house --id 1
promptbook surveys add --id 1 --submitted-on 2027-03-10 \
  --rating 5 --recommend yes
promptbook surveys summary --id 1
```

Usher shifts cannot double-book a person on one
performance. House incidents age by severity. Lost
property can only be claimed by a named claimant, and
held items surface in the stale report. Merchandise
sales draw stock down atomically and are refused beyond
stock on hand.

```bash
promptbook usher-shifts add --id 1 --person-id 2 \
  --starts-at 18:30 --ends-at 22:30 --role lead
promptbook house-incidents add --reported-on 2027-03-01 \
  --kind medical --severity serious \
  --description "Patron fainted in the foyer"
promptbook house-incidents open --as-of 2027-03-11
promptbook lost-property add --found-on 2027-03-01 \
  --description "Blue umbrella" --location cloakroom
promptbook lost-property status --id 1 --status claimed \
  --claimed-by Ada
promptbook merchandise add --code MERCH-PROG \
  --name Programme --price-cents 5.00 --stock 10
promptbook merch-sales sell --id 1 --sold-on 2027-03-01 \
  --quantity 3
promptbook merchandise summary
```
