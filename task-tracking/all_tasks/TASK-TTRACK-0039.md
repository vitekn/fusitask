# Write linked rows in the same order on every run

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0039 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-02 (major) of the code review.

`SprintEntity._sync_group()` collects removed, added, and reassigned tasks in sets of IDs. Python randomizes string hashing per process, so the order changes between runs. Assigning four tasks to one user in a sprint card gave four different row orders in the profile over six runs. [§6](../../docs/technical-specification.md#6-file-changes-and-saves) says that writes are deterministic.

### Implementation

1. In `SprintEntity._sync_group()`, build `removed`, `added`, and `reassigned` as lists that follow the row order of `before` and `after`. Find the first conflict and load the tasks in that order.
2. Replace set operations with ordered ones, such as `dict.fromkeys([*before, *after])`, in `TaskEntity._sync_epics()`, `_sync_sprint_backlinks()`, and `_sync_linked_tasks()`, and in `EpicEntity._sync_tasks()` and `_sync_linked_epics()`.
### Tests

- Reassigning several tasks in one sprint card, run in separate processes with different `PYTHONHASHSEED` values, writes the profile rows in the sprint's row order each time.
- With two invalid rows in one link section, each run reports the first one.
### Delivery

The same edit produces the same files and the same error on every machine.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
