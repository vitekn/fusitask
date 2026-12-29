# List the tasks that are ready to start

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0102 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Add the `ready_tasks` view, so that `SELECT id, title FROM ready_tasks` answers "what can I start next?" without a join.

A task is ready when it has the first status of the task workflow and every task it `is blocked by` has the last one. With the starter's workflow, that is a `TODO` task whose blockers are all `DONE`.

### Implementation

1. In `build_database()`, create the view `ready_tasks` with the columns of `tasks`. Take the two statuses from `Configuration.task_workflow.values`, and escape quotes in them. A blocker without a card counts as unfinished.
2. Add the view and an example to the starter's `docs/workflows.md`, and use it in the `task-tracker` skill for choosing the next task. Update `CHANGELOG.md`.
3. In `docs/roadmap.md`, reduce idea 2 to the dependency graph.
### Tests

- A task without blockers and one whose blockers are all finished are ready. A task with one unfinished blocker is not, and neither is a task already in progress.
- A task blocked by a missing card, or by itself, is not ready.
- With a workflow of other statuses, one of them with an apostrophe, the view uses the first and the last.
### Delivery

One query lists the work that can start now. The view only reports: a task's status can still change while its blockers are open.
### Notes

The view reads the `is blocked by` rows of the task itself. The commit adds the row when the link is written on the other card. A commit made without the hooks can leave it out, and the view then misses that blocker.
## Epics
- [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md)
## Depends on
- is blocked by [TASK-TTRACK-0101](TASK-TTRACK-0101.md) Join cards through a links table
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
