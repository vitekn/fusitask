# Report Git failures instead of crashing the checker

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0048 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-12 (minor) of the code review.

`CalledProcessError` is neither a `ValueError` nor an `OSError`, so `validate_cards()` does not catch it. Outside a Git repository, `check_task_tracking.py` ends with a traceback.

### Implementation

1. In `git.py`, add `GitError(ValueError)` with the command, directory, and Git's stderr. Raise it from `run_git()` and the functions built on it.
2. In `validate_cards()`, look up the repository root first. When that fails, return 0 cards and one diagnostic.
3. Delete the `CalledProcessError` branches in `hooks.py`, `card_changes.py`, `ttrack.py`, and `create-project.py` that `GitError` makes unnecessary. Keep their advice to run the command inside the checkout.
### Tests

- Checking a tracker outside a Git repository gives one diagnostic, exits with 1, and prints no traceback.
- A Git failure during a commit still prints the failed command and Git's message.
### Delivery

Every command reports a Git failure as a message.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- is blocked by [TASK-TTRACK-0047](TASK-TTRACK-0047.md) Run Git through one module
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
