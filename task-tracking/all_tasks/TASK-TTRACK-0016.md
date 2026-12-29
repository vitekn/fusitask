# Write a sprint row that a status change moves in canonical form

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0016 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

A second `--compare` before committing can still change a file, which [§6](../../docs/technical-specification.md#6-file-changes-and-saves) forbids. Found while working on [TASK-TTRACK-0015](TASK-TTRACK-0015.md):

1. A committed running sprint has a row written in shorthand, such as `- TASK-FOO-0001 Assignee:[]`, and only a `### TODO` heading.
2. A status change moves the row into a `### DONE` heading that the first run adds. The row was not edited, so it keeps its shorthand.
3. The second run sees the row under an added heading, counts it as edited, and rewrites it as `- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Title Assignee:[]`.

### Implementation

1. In `SprintEntity.move_task_to_status` (`model/entities/sprint_entity.py`), write a row it moves in canonical form and keep its assignee marker, so the first run writes what a second run would.
### Tests

- With the committed sprint above, a status change makes the first `--compare` write the canonical row under `### DONE`, and a second run changes no file.
- A row already in its target group keeps its place and spelling.
## Epics
- [EPIC-TTRACK-0004](../all_epics/EPIC-TTRACK-0004.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
