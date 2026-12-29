# Refuse an epic cycle when a project row moves

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0066 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Moving a row in a project's `## Epics` sets the epic's parent without a cycle check. The project's own tree cannot hold a cycle, but one can run through another project's epics, and today only `validate_cards` reports it, after the cards are written.

### Implementation

1. In `sync_project_epics` (`sync/links.py`), after the new parent's bare row is added, call `_check_new_parent(parent, epic, row)` for each epic given a parent. Its second-parent check passes because the old parent link is already removed, and its walk up the working cards' `has parent` rows reports the moved row when it reaches the epic. Widen its `row` parameter to accept the project row.
2. Add a `CHANGELOG.md` entry.
### Tests

- Project P lists epics A and B at the top level. A's parent is X, an epic of another project, and X's parent is B. Nesting B's row under A is reported at that row.
### Delivery

The commit refuses every epic cycle itself, at the row that closes it.
## Epics
- [EPIC-TTRACK-0010](../all_epics/EPIC-TTRACK-0010.md)
## Depends on
- blocks [TASK-TTRACK-0067](TASK-TTRACK-0067.md) Check only the changed cards on commit
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
