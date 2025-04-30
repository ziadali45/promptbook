# Volunteers

A volunteer applies, becomes active, and takes shifts.
Only an active volunteer can be scheduled, a worked
shift must record its minutes, and a volunteer with
scheduled shifts cannot be made inactive until those
shifts are settled.

```bash
promptbook volunteers add --code VOL-USHER \
  --name "Uma Usher" --skills "front of house" \
  --joined-on 2027-01-10
promptbook volunteers status --id 1 --status active
promptbook volunteer-shifts add --id 1 \
  --production-id 1 --shift-on 2027-03-01 \
  --role usher --minutes 180
promptbook volunteer-shifts status --id 1 --status worked
promptbook volunteers by-status
promptbook volunteer-shifts by-role
promptbook analytics volunteer-hours
```

The hours report shows worked minutes, worked shifts,
and no-shows per production, so contributed time and
reliability are measured from the same records.
