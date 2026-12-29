# Order sprint status groups by project and sprint state

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0019 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Order the `### <status>` groups in sprint cards by the sprint's state, using the [project group order](../../docs/technical-specification.md#project-sprint-settings) for active sprints.

### Implementation

[TASK-TTRACK-0027](TASK-TTRACK-0027.md) keeps the sprint groups in a dictionary named after the workflow values. [TASK-TTRACK-0028](TASK-TTRACK-0028.md) takes the workflow from the required `taskWorkflow`.

1. Order the sprint groups that `SprintCard` and `SprintEntity` build:
   - An active sprint writes its groups in the owning project's `project_sprint_order`.
   - A backlog sprint keeps its groups in written order.
   - Both append the missing workflow values in workflow order.
   - A completed sprint keeps its groups as written, including retired statuses, and appends nothing.
2. Describe `taskStatusOrder` in the format guide.
### Tests

- A project order override reorders that project's active sprint groups, and another project keeps the workflow order.
- A backlog sprint keeps its written group order and appends the missing workflow values.
- A completed sprint with a retired status heading loads and keeps it. An open or running sprint with one is reported at its heading.
- A second `--compare` leaves the live tracker unchanged.
## Epics
- [EPIC-TTRACK-0006](../all_epics/EPIC-TTRACK-0006.md)
## Depends on
- is blocked by [TASK-TTRACK-0018](TASK-TTRACK-0018.md) Load the tracker configuration in the v2 model and remove the v1 reader
- is blocked by [TASK-TTRACK-0027](TASK-TTRACK-0027.md) Reorganize field rules, sprint groups, and card checks for configured values
- is blocked by [TASK-TTRACK-0028](TASK-TTRACK-0028.md) Require the task workflow in the tracker configuration
- blocks [TASK-TTRACK-0029](TASK-TTRACK-0029.md) Migrate cards through versioned task workflow changes
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
