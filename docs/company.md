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
  --issued-on 2027-01-15 --expires-on 2028-01-15
promptbook gift-vouchers redeem --id 1 --redeemed-on 2027-03-01 \
  --amount-cents 20
promptbook gift-vouchers liability --as-of 2027-03-02
```

## Insurance

A claim can only open against a policy that covered the
incident date, and settlement never exceeds the claim.

```bash
promptbook insurance-policies add --code INS-PL \
  --insurer StageCover --kind public_liability \
  --cover-cents 10000 --starts-on 2027-01-01 --ends-on 2027-12-31
promptbook insurance-claims add --id 1 --claimed-on 2027-06-10 \
  --incident-on 2027-06-01 --amount-cents 250
promptbook insurance-claims settle --id 1 --settled-cents 20000
promptbook insurance-policies expiring --as-of 2027-12-01
```

## Literary submissions

Submissions move received, reading, shortlisted,
commissioned or declined. Shortlisting needs a reader
report; the first report starts the reading flow.

```bash
promptbook submissions add --code SUB-001 \
  --title "The Long Interval" --writer "Jo March" \
  --submitted-on 2027-01-20
promptbook reader-reports add --id 1 --reader "Sam" \
  --reported-on 2027-02-01 --score 82 --recommendation develop
promptbook submissions board
promptbook submissions stale --as-of 2027-06-01
```

## Workshops

Enrolments draw places against capacity; a full or
cancelled workshop refuses new enrolments.

```bash
promptbook workshops add --code WS-VOICE --title "Voice" \
  --session-on 2027-03-15 --starts-at 10:00 --ends-at 13:00 \
