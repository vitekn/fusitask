# Fill derivable fields in draft documents

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0010 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Writing a card already fills derivable rows: a missing `FIELD_ID` comes from the path, a task's missing status becomes `TODO` and its missing assignee empty, a user profile's ID comes from its filename stem, and an edited ID of a committed card is restored from history. Two [derivable field rules](../../docs/technical-specification.md#derivable-fields) remain. An empty value such as `{FIELD_ID}:{}` or `{FIELD_STATUS}:{}` fails instead of being filled. A `FIELD_ID` that differs from the card's filename is accepted silently.

### Implementation

1. In the task, epic, sprint, and project entity constructors (`model/entities/`), treat an empty `FIELD_ID` or `FIELD_STATUS` value like a missing row. Derive the ID from the path and use `TODO` as the status until milestone B reads the workflow default.
2. In `validate_cards` (`ttrack_git/validate.py`), report a `FIELD_ID` that differs from the card's filename at the field line.
### Tests

- A new task with `{FIELD_ID}:{}` and `{FIELD_STATUS}:{}` is written with its path ID and `TODO`.
- `check_task_tracking.py` reports a task whose `FIELD_ID` names another task and exits with status 1. An edited ID of a committed card is still restored from history.
## Epics
- [EPIC-TTRACK-0004](../all_epics/EPIC-TTRACK-0004.md)
## Depends on
- is blocked by [TASK-TTRACK-0008](TASK-TTRACK-0008.md) Resolve plain-text prerequisites with focused patches
## Sprints
### Active
- [SPRINT-TTRACK-0002](../all_sprints/SPRINT-TTRACK-0002.md) The first sprint [RUNNING]
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
