# Link tasks, epics, assignees, and sprints

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0071 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Link the seeded cards from one end at a time, as `docs/workflows.md` shows, and check that each publish writes the other end.

### Implementation

1. Run by hand on `seed()`'s tracker: add a task to an epic from the task's `## Epics` and another from the epic's `## Tasks`; add `blocks`, `duplicates`, and `relates to` links by bare ID; assign a task and an epic; add tasks to the backlog sprint under their status, start the sprint by moving its row to `active.md`, change a task's status, and close the sprint. Make the first attempt at a link to a missing card, an unknown role, and a self-link, and fix each from the message.
2. Add `e2e/test_links.py`: each publish writes the reciprocal rows, the profile lists, the sprint backlinks and groups, and the schedule; each mistaken link fails at its row and pushes nothing.
### Tests

- Each link scenario passes, or fails with a report of the step whose cards or message differ.
### Delivery

The suite proves the commit writes the other end of every relationship a user edits.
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
