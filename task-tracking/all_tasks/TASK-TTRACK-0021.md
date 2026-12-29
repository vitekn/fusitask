# Apply sprint membership edits from the task and remove backlog entries on activation

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0021 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

A sprint membership can be edited only in the sprint card today: `TaskEntity.on_links_changed` ignores the task's `## Sprints` lists. Adding a task to an active sprint also leaves its backlog sprint entries in place. This task completes the [active and backlog sprint rules](../../docs/technical-specification.md#active-and-backlog-sprint-normalization).

### Implementation

1. Handle `Sprints/Active` in `TaskEntity.on_links_changed`. An added backlink appends `InSprintTaskLink.fromTaskId(task, sprint)` to the sprint's group for the task's status, and a removed backlink removes the task's row. A row already in place agrees with the edit.
2. Report an added `Sprints/Backlog` backlink at its row, asking for a row under a status heading in the backlog sprint card. A removed backlog backlink removes the row. Report an added or removed `Sprints/Completed` backlink, as `SprintEntity.on_links_changed` does for a closed sprint.
3. Add `TaskEntity.leave_backlog_sprints()`: remove the task's row from each sprint in its `backlog_sprints` and clear those backlinks. Keep the order of the other rows. Call it when the task joins an active sprint: from the sprint side in `SprintEntity.on_links_changed`, from the task side in step 1, and for each member in `SprintEntity.change_state` when a sprint becomes `RUNNING`.
4. Describe task-side membership edits and backlog removal in the format guide.
### Tests

- Adding an active backlink in the task writes the sprint row in the task's status group with its assignee marker. A second run changes no file. Removing the backlink removes the row.
- An added backlog or completed backlink is reported at its row.
- Adding a task to an active sprint from the sprint card removes its rows from two backlog sprints and their backlinks, and the other backlog rows keep their order.
- Moving a backlog sprint to `active.md` removes its members from the other backlog sprints.
## Epics
- [EPIC-TTRACK-0005](../all_epics/EPIC-TTRACK-0005.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
