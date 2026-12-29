# Keep the call stack out of ParseError messages

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0056 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-23 (minor) of the code review.

`ParseError` puts the call stack in its message, and `without_stack()` removes it again with a regular expression. That also removes a quoted card line that starts with `stack: `, so the user sees an error without the line it is about.

### Implementation

1. In `ParseError`, store `source`, `expected`, `instruction`, and `stack` as attributes, and leave the stack out of the message.
2. Delete `without_stack()` and its uses in `hooks.py` and `validate.py`.
3. In `ttrack.py`, print `error.stack` after the message of a `ParseError`.
4. Update the description of `ParseError` in `architecture.md`.
### Tests

- A malformed card line that starts with `stack: ` is shown in the hook's message.
- `ParseError.stack` names the calls that the message named before, and `ttrack.py --compare` still prints them.
### Delivery

Hook messages keep their content. `check_task_tracking.py` no longer prints a stack line under each problem.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
