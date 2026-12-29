# Reject impossible closure and comment dates

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0041 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-07 (minor) of the code review.

`DateTime` checks digits, not the calendar. A closed sprint with `| FIELD_CLOSED_AT | 2026-99-99T00:00:00Z |` passes `validate_cards()`. A comment dated `2026-02-30T00:00:00Z` is refused, but without its line. Start and end times are already checked by the schedule rules.

### Implementation

1. In `SprintEntity.check()`, pass a nonempty `FIELD_CLOSED_AT` to `split_utc_timestamp()` and raise `ParseError` at that row when it fails.
2. In `_read_comment()` of `comment_section.py`, do the same for the creation time inside the existing `try` block, so the error names the author line.
### Tests

- A closed sprint with an impossible closure date is reported at its `FIELD_CLOSED_AT` row, and its card is not written.
- Correcting a committed impossible closure date is accepted.
- A comment with an impossible date is reported at its author line.
### Delivery

The commit check refuses impossible dates and names the line to fix.
### Notes

Keep the `DateTime` constructor as it is. The historical card is read through the same constructor, so a check there would reject the committed version and block the repair.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
