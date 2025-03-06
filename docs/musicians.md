# Pit musicians

An engagement binds a player to a production chair for a
run window, with the total fee in USD cents. Confirming
an engagement is refused when the same player already
holds a confirmed engagement overlapping the window, so a
musician cannot be double-booked across productions.

```bash
promptbook musician-engagements add --code ENG-VIOLIN-1 \
  --instrument violin --person-id 3 --production-id 1 \
  --starts-on 2027-03-01 --ends-on 2027-03-20 \
  --fee-cents 2400.00
promptbook musician-engagements status --id 1 \
  --status confirmed
promptbook musician-engagements fees
```

Each call is one service under an engagement, optionally
tied to a performance, with its own fee and an optional
doubling instrument. A call moves `scheduled` to
`played`; settling a played call marks it `paid` and
adds its fee to the engagement paid total in the same
transaction. Settling is the only route to `paid`, and
an engagement with payments cannot be cancelled.

```bash
promptbook musician-calls add --id 1 \
  --call-on 2027-03-01 --fee-cents 300.00 \
  --doubling-instrument viola
promptbook musician-calls status --id 1 --status played
promptbook musician-calls settle --id 1
promptbook musician-calls by-instrument
promptbook analytics musician-exposure
```

The exposure report shows confirmed fee and outstanding
balance per production, with the distinct player count.
