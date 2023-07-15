# Rehearsals, calls, scenes, and action items

Rehearsals belong to a production and carry a date, start
and end times, a venue note, and who called them.

```bash
promptbook rehearsals schedule --id 1 --rehearsal-on 2027-02-01 \
  --starts-at 10:00 --ends-at 13:00 --called-by Sam --venue "Studio A"
promptbook rehearsals list --id 1
promptbook rehearsals between --since 2027-02-01 --until 2027-02-28
```

## Calls and attendance

A call binds one person to one rehearsal, optionally in a
role from the same production. A person cannot be called
to two rehearsals whose times overlap on the same day.

```bash
promptbook calls add --rehearsal-id 1 --person-id 2 --role-id 3
promptbook calls sheet --id 1
promptbook calls status --id 1 --status attended --arrived-at 09:55
promptbook calls status --id 2 --status absent --absence-reason illness
promptbook calls attendance --id 1
promptbook calls hours --id 1
promptbook calls person --id 2
```

Attendance moves `called -> confirmed -> attended/late/
absent/excused`. Attended and late calls may carry an
arrival time; absent and excused calls may carry a reason.
The hours report counts attended and late calls at the
full rehearsal length, in minutes per person.

## Scenes

Scenes are the act/scene breakdown. Each act/scene pair is
unique inside its production, and the breakdown report
lists scenes in running order with cumulative estimated
minutes, excluding cut scenes.

```bash
promptbook scenes add --id 1 --act-number 1 --scene-number 1 \
  --title Elsinore --estimated-minutes 8
promptbook scenes breakdown --id 1
promptbook scenes status --id 1 --status rehearsing
```

## Action items

Action items are rehearsal notes someone must close, with
a category, priority, optional owner, and due date. An
item marked done must carry its completion date; reopening
clears it.

```bash
promptbook actions add --id 1 --title "Fix the trap door" \
  --category safety --priority urgent --due-on 2027-02-03
promptbook actions overdue --id 1 --as-of 2027-02-05
promptbook actions status --id 1 --status done --completed-on 2027-02-04
```
