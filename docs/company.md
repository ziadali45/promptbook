# Company operations

Auditions, payroll, gift vouchers, insurance, literary
submissions, workshops, storage, access keys, and sponsors:
the running of the company around the productions.

## Auditions

A session belongs to a production and optionally one role.
Bookings respect session capacity and slot windows; scores
and casting decisions need a seen auditionee.

```bash
promptbook audition-sessions add --id 1 --session-on 2027-02-10 \
  --starts-at 10:00 --ends-at 13:00 --capacity 12
promptbook auditionees add --id 1 --name "Nia" --slot-at 10:15
promptbook auditionees status --id 1 --status seen
promptbook auditionees score --id 1 --score 88
promptbook auditionees decide --id 1 --decision offered
promptbook audition-sessions board --id 1
```

## Payroll

A run covers one pay period. Payslip net is always gross
minus deductions, derived never entered. Lines lock once
the run is approved, and an empty run cannot be approved.

```bash
promptbook payroll-runs add --code PAY-2027-03 \
  --period-start 2027-03-01 --period-end 2027-03-31
promptbook payslip-lines add --id 1 --person-id 1 \
  --gross-cents 3000 --deductions-cents 450
promptbook payroll-runs totals --id 1
promptbook payroll-runs history --id 1
```

## Gift vouchers

Redemptions draw the balance down in the same transaction
that records them. Redeeming past the balance or after
expiry is refused, never clamped.

```bash
promptbook gift-vouchers add --code GV-100 --face-cents 50 \
