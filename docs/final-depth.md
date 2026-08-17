# Final core depth

The last registers deepen the core domains rather than
adding new ones. Every register follows the same shape:
a guarded creator, a state transition that refuses to
repeat, and a summary with exact counts and basis-point
shares. All leaves register under `productions`.

## Productions and performances

- Understudy swaps confirm who covers a role tonight;
  unannounced covers are counted for front of house.
- Load-ins plan crew and trucks per venue date and
  advance planned, arrived, complete.
- Photo calls compare scenes planned against scenes
  shot; recording consents are scoped per person and
  withdrawal is recorded, never deleted.
- Crew calls count arrivals per department; latecomer
  holds keep seats past curtain until seated or lost.
- Comp approvals cap free seats at a tenth of capacity
  and refuse self-approval.

## Ticketing and finance

- Refund requests cap seats and amount at the sale,
  then move pending, approved, paid.
- Royalty statements freeze gross and rate per period;
  invoice reminders snapshot the amount chased.
- Box office shifts and discrepancies report till
  variance instead of absorbing it; cash counts flag
  any difference for a second count.
- Price changes and seat upgrades record old and new
  values and reverse without deleting history.
- Grant claims cannot overdraw the award; bill
  approvals and budget reviews snapshot amounts at
  decision time; payment plans split outstanding
  balances into instalments rounding up.

## Rehearsals

- Fight calls cannot complete until weapons are
  checked and a fight director is named.
- Late arrivals separate excused from unexcused
  minutes; scene timings total overrun against target.
- Room setups count layout labour; warmups record
  vocal and physical preparation minutes banked.

## Example

```bash
promptbook productions royalty-draft --id 1 \
  --period-label 2027-03 --gross-cents 1000000 --rate-bp 800
promptbook productions royalty-summary --id 1
promptbook productions refund-liability
