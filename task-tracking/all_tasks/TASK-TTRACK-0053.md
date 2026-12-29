# Define project codes and placeholder numbers once

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0053 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-22 (minor) of the code review.

Four places take the project code from an ID with `split("-")[1]`, and four files test for the `-0000` placeholder with `endswith()`.

### Implementation

1. Add a `project_code` property to the task, epic, sprint, project, and sprint list IDs in `entity_ids.py`.
2. Use it in `add_to_project()`, in `SprintEntity.on_card_added()`, `on_title_changed()`, and `normalize()`, and where `validate.py` and `create_project.py` read `path.name`.
3. Add `is_placeholder(value)` to `entity_ids.py`, and use it in `restore_committed_id()`, the task and sprint constructors, and `drafts.py`.
### Tests

- Each ID type returns its project code, including a code that contains digits.
- The existing draft and placeholder tests pass unchanged.
### Delivery

Behavior stays the same. A change to either rule has one place.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- blocks [TASK-TTRACK-0054](TASK-TTRACK-0054.md) Share the code of parallel fields, lists, and reciprocal links
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
