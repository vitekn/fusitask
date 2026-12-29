# Refuse a tracking root outside the repository in every command

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0044 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-13 (minor) of the code review.

`tracking_root()` in `hooks.py` checks only that the directory exists. `ttrack.py --tracking-root ..` and `create-project.py --tracking-root ..` therefore accept a directory outside the repository. `install-hooks.py` refuses the same path in its own `_tracking_root()`.

### Implementation

1. Move the installer's checks into `tracking_root()`: the directory must be inside the worktree and belong to the same repository, not to a submodule. Raise `ValueError` with the installer's explanations.
2. Make `_tracking_root()` in `install-hooks.py` call `tracking_root()`, turn its `ValueError` into `InstallError`, and keep only the `CONFIG` check.
### Tests

- `ttrack.py` and `create-project.py` refuse a path outside the worktree and a path inside a submodule, and write nothing.
- The installer's existing refusals keep their messages.
- A commit from a linked worktree still finds its tracking root.
### Delivery

All commands accept the same tracking roots as the installer.
### Notes

The ownership check asks Git for the top of the worktree. It needs the environment from [TASK-TTRACK-0038](TASK-TTRACK-0038.md), or it would refuse commits from linked worktrees.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- is blocked by [TASK-TTRACK-0038](TASK-TTRACK-0038.md) Compare cards with history when committing from a linked worktree
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
