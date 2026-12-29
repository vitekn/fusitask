# Write, copy, and refuse comment changes

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0073 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Write comments as "Add a comment" in `docs/workflows.md` shows, and check the rules that keep them stable.

### Implementation

1. Run by hand on `seed()`'s tracker: publish a draft without `ttrack.account`, set it from the message, and publish again; add a second draft above the first; write a full record by hand; copy a record with its UUID to another task; edit a committed body; then try to delete a committed record and to change its UUID.
2. Add `e2e/test_comments.py`: drafts get a UUID, the author, and the time and move after older records; the hand-written and copied records get new UUIDs; the edited body keeps its UUID; the deletion and the UUID change fail at `## Comments`, name the record, and push nothing.
### Tests

- Each comment scenario passes, or fails with a report of the step whose records or message differ.
### Delivery

The suite proves comments keep unique, stable IDs through every edit a user makes.
## Epics
- [EPIC-TTRACK-0011](../all_epics/EPIC-TTRACK-0011.md)
## Depends on
- is blocked by [TASK-TTRACK-0070](TASK-TTRACK-0070.md) Create each kind of card from its template
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
