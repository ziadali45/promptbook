# Rigging systems

A rigging system records its venue, production, rated
load capacity in kilograms, and inspection dates. It
stays `in_service` only while inspection is current;
returning a system to service without a next inspection
date is refused, and a system with scheduled inspections
cannot be decommissioned.

```bash
promptbook rigging-systems add --code RIG-FLY-1 \
  --name "Fly bar one" --load-capacity-kg 500 \
  --installed-on 2026-06-01 \
  --next-inspection-on 2027-06-01
promptbook rigging-inspections add --id 1 \
  --inspector "Rita Rigger" --inspected-on 2027-05-20 \
  --load-tested-kg 450 --result passed \
  --next-due-on 2027-11-20
promptbook rigging-inspections complete --id 1
promptbook rigging-systems by-status
promptbook rigging-inspections by-result
promptbook analytics rigging-due --as-of 2027-12-01
```

Completing an inspection is the only route to
`completed`: it moves the system last and next
inspection dates with the result, takes the system out
of service on a failed result, and refuses a load test
above the rated capacity.
