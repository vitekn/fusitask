# Check comment IDs across task and epic cards

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0033 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Make the validator's tracker-wide comment ID check cover epic comments as well as task comments.

### Implementation

1. In `validate.validate_cards`, run the comment ID check for `TaskEntity` and `EpicEntity`, and update the docstring.
### Tests

- The validator reports a comment ID that a task and an epic both use, at the second card's comment heading.
- It reports a comment ID that two epics both use.
### Delivery

`check_task_tracking.py` and the pre-commit hook reject a comment ID already used in any task or epic.
## Epics
- [EPIC-TTRACK-0007](../all_epics/EPIC-TTRACK-0007.md)
## Depends on
- is blocked by [TASK-TTRACK-0030](TASK-TTRACK-0030.md) Read and write comment records in task and epic cards
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
