# Normalize draft dates and periods

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0009 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Sprint schedule fields accept only canonical values, so `{FIELD_START_TIME}:{today}` fails with "Invalid datetime" and `{FIELD_DURATION}:{2 weeks}` fails with "Invalid duration". This task lets a person write dates and periods the way they say them, and writes the canonical value.

The examples use the reference instant Monday `2026-11-23T14:20:05Z`.

### Date forms

Date forms apply to `FIELD_START_TIME` and `FIELD_END_TIME`, and in phase 2 to custom `date` and `datetime` fields.

| Input | Meaning | Example → date-time field |
| --- | --- | --- |
| `today`, `tomorrow`, `yesterday` | The reference date, one day later, or one day earlier | `tomorrow` → `2026-11-24T09:00:00Z` |
| `now` | The reference instant. Date-time fields only. | `now` → `2026-11-23T14:20:05Z` |
| `in PERIOD` | The reference plus a period | `in a week`, `in week`, `in 1w` → `2026-11-30T09:00:00Z`. `in 3 hours` → `2026-11-23T17:20:05Z` |
| `PERIOD ago` | The reference minus a period | `2 days ago` → `2026-11-21T09:00:00Z` |
| `WEEKDAY` | The first such day on or after the reference date | `monday` → `2026-11-23T09:00:00Z`. `fri` → `2026-11-27T09:00:00Z` |
| `next WEEKDAY` | The first such day after the reference date | `next monday` → `2026-11-30T09:00:00Z` |
| `DD`, `DD.MM`, `DD.MM.YYYY` | The day in the reference month and year, the day and month in the reference year, or the date as written | `5` → `2026-11-05T09:00:00Z`. `05.12` → `2026-12-05T09:00:00Z` |
| `YYYY-MM-DD` | The date as written | `2026-12-05` → `2026-12-05T09:00:00Z` |
| Any form above, then ` HH:MM` | The time in UTC, as a 24-hour clock. Date-time fields only. | `tomorrow 14:30` → `2026-11-24T14:30:00Z` |
| Canonical value | Kept as written | `2026-11-23T09:00:00Z` |

A date-only input writes `T09:00:00Z` in a date-time field and `YYYY-MM-DD` in a date field. `now` and a period with hours or minutes keep the reference time to the second.
### Period forms

Period forms apply to `FIELD_DURATION`. A period is one or more terms such as `2 weeks`, `1w 3d` or `1 week and 2 days`. The result is written with `Duration.format_seconds`.

| Input | Example → `FIELD_DURATION` |
| --- | --- |
| A count and a unit | `2 weeks` → `P14D`. `36h` → `P1DT12H` |
| `a` or `an` and a unit, or a unit alone | `a week`, `week` → `P7D` |
| Several terms | `1w 3d`, `1 week, 3 days` → `P10D` |
| Months or years | The days from the resolved `FIELD_START_TIME` to the same time that many months or years later. With the start `2026-11-23`, `1 month` → `P30D`. With the start `2027-01-31`, `1 month` → `P28D`. |
| Canonical value | Kept as written, such as `P14D` |
### Units

| Unit | Accepted words | In a date | In a period |
| --- | --- | --- | --- |
| Minute | `minute`, `minutes`, `min`, `mins` | Date-time fields only, counted from the reference instant | Minutes |
| Hour | `hour`, `hours`, `h`, `hr`, `hrs` | Date-time fields only, counted from the reference instant | Hours |
| Day | `day`, `days`, `d` | Calendar days | 1 day |
| Week | `week`, `weeks`, `w`, `wk`, `wks` | 7 calendar days | 7 days |
| Month | `month`, `months`, `mo` | Calendar months. A day the target month lacks becomes its last day. | Days counted from the start |
| Year | `year`, `years`, `y`, `yr`, `yrs` | Calendar years. 29 February becomes 28 February in a non-leap year. | Days counted from the start |
### Reading rules

- Trim the value, treat runs of spaces and tabs as one space, and match the English words without regard to case.
- A count is a whole number of digits, or `a` or `an`. A single unit without a count means one. The count and unit can be joined, as in `2w` or `3days`. Terms can be separated by spaces, commas, or `and`.
- Each unit appears at most once in a period. Apply the terms from the largest unit to the smallest, so `31.01` plus `1 month 1 day` gives `01.03` in a non-leap year.
- A zero count is allowed: `in 0 days` is today. `0 days` writes `PT0S`, which only a completed sprint accepts.
- Weekdays use their full English names or the first three letters, such as `wed`.
- `DD` and `DD.MM` can resolve to a past date. `DD.MM` is day first. Write `YYYY-MM-DD` to avoid any doubt.
- Capture one reference instant in UTC, to the second, per run, so every card in a run resolves against the same instant.
- Apply the forms only to rows changed since `HEAD`, including the rows of a new card. A committed unchanged row must already be canonical. `FIELD_CLOSED_AT` and comment `FIELD_CREATED_AT` accept no forms.
- Report these at the row, naming the expected forms:
  - an unknown word;
  - the unit `m`, which could be months or minutes, with a hint to write `min` or `mo`;
  - a repeated unit;
  - a date that does not exist, such as `31.02`;
  - a time outside `00:00`–`23:59`;
  - a result outside the years 1–9999;
  - hours or minutes in a date field;
  - a time after a period with hours or minutes;
  - a bare period in a date field, with a hint to write `in 2 weeks` or to put `2 weeks` in `FIELD_DURATION`;
  - a bare number in a period field;
  - months or years in `FIELD_DURATION` without a start.
### Implementation

Implement all reading and resolving of the forms in a separate module, `model/date_forms.py`. Fields, entities and the factory only call its two functions and hold no rules of their own, so the grammar can change without touching the card model.

1. Create `model/date_forms.py` with `resolve_date(text, reference, *, with_time)` and `resolve_period(text, start)`. They return the canonical text, return a canonical value unchanged, and raise `ValueError` that names the expected forms. Keep the unit words, weekday names and calendar arithmetic in this module. Reuse `Duration.format_seconds` and the helpers in `_utc.py`.
2. Declare `reference_time` on `EntityFactory`, an aware UTC `datetime` without microseconds. Set it in the `ObjectStorage` constructor. `sync_card_changes` uses one storage per run, so the run shares one instant. Replace `datetime.now` in `SprintEntity._activate` and `SprintEntity._close` with it.
3. In `SprintEntity.__init__`, resolve a changed start or end row with `resolve_date` and a changed duration row with `resolve_period`, passing the resolved start. Build each field from the resolved text and keep the row's changed lines, so the row is written. Raise a `ValueError` as a `ParseError` at the row. `SprintEntity._normalize_schedule` then checks the schedule as for canonical values.
4. Describe the forms after the sprint schedule paragraph of the [format guide](../../product/git-store/starter/docs/format.md). [§6](../../docs/technical-specification.md#dates-and-periods) already holds these rules.
### Tests

- Resolve every form against the reference instant above:
  - each keyword;
  - `in` and `ago` with each unit and with combined terms;
  - `a`, `an`, a missing count, and joined counts;
  - a weekday on the reference date and `next` that weekday;
  - `DD`, `DD.MM`, `DD.MM.YYYY` and `YYYY-MM-DD`;
  - a time suffix;
  - a month-end change, such as `31.01` plus one month;
  - 29 February plus one year;
  - mixed case and spacing;
  - canonical values unchanged.
- Report each refusal in the reading rules at its row.
- Through `sync_card_changes`:
  - a new sprint with `{FIELD_START_TIME}:{monday}` and `{FIELD_DURATION}:{2 weeks}` gets its canonical start, duration, and end;
  - a committed canonical row stays as written;
  - two sprints in one run use one reference instant;
  - a second run changes no file.
- An active sprint whose resolved end is not after its start, such as start `today` and end `yesterday`, is reported.
## Epics
- [EPIC-TTRACK-0004](../all_epics/EPIC-TTRACK-0004.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
