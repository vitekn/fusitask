# Use snake_case for method names

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0059 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-21 (minor) of the code review.

Accessors and constructors such as `getId()` and `fromPath()` use camelCase, while newer methods use snake_case. Several getters only return a public attribute.

### Implementation

1. Rename the remaining `from...` constructors, such as `fromPath()` to `from_path()`, and `DocumentText.getText()` and `getLines()` to `get_text()` and `get_lines()`.
2. Delete `getId()`, `getStatus()`, `getState()`, `getStartTime()`, `getEndTime()`, `getClosedAt()`, and `getDuration()`. Read the attribute each one returns.
3. Update the names in `architecture.md`.
### Tests

- The suite and the type check pass. No method in `ttrack_git` has a camelCase name.
### Delivery

Behavior stays the same.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- is blocked by [TASK-TTRACK-0054](TASK-TTRACK-0054.md) Share the code of parallel fields, lists, and reciprocal links
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
