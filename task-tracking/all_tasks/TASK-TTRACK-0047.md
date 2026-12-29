# Run Git through one module

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0047 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-14 (minor) of the code review.

Eight files start Git themselves, and four places check separately whether `HEAD` exists. The environment, quoting, and error handling differ between them, which caused R-01, R-03, and R-12.

### Implementation

1. Add `ttrack_git/git.py`, which imports only the standard library:

| Function | Replaces |
| --- | --- |
| `run_git(directory, *args)` | `_git()` in `hooks.py` and the `subprocess` calls in `card_changes.py`, `code_migration/`, and `object_storage.py` |
| `list_paths(directory, *args)` | Each listing call, always with `-z` |
| `head_commit(directory)` | The four `rev-parse --verify` checks; returns None before the first commit |
| `repository_root(directory)` | `rev-parse --show-toplevel` in `hooks.py`, `ttrack.py`, and `create-project.py` |
| `changed_lines(path)` | The Git half of `DocumentText.fromFile()` |
| `historical_tracking_root(tracking_root, commit)` | The function of that name in `card_changes.py` |
| A context manager for the hook environment | The removal and restoring of variables in `pre_commit()` |

2. Change the callers one file at a time. `DocumentText.fromFile()` keeps reading the file and asks `changed_lines()` for the markers.
3. Use `list_paths()` in `_blocked_paths()`, so its messages show non-ASCII names unquoted.
4. In `install-hooks.py`, call `run_git()` and turn its error into `InstallError`.
### Tests

- The existing suite passes without changes to its expected results, apart from import paths.
- A symlink with a non-ASCII name in the tracker data is reported under its real name.
### Delivery

Behavior stays the same. Later Git fixes are made in one place.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- is blocked by [TASK-TTRACK-0038](TASK-TTRACK-0038.md) Compare cards with history when committing from a linked worktree
- is blocked by [TASK-TTRACK-0040](TASK-TTRACK-0040.md) Notice edits to non-ASCII card names in a workflow change
- blocks [TASK-TTRACK-0048](TASK-TTRACK-0048.md) Report Git failures instead of crashing the checker
- blocks [TASK-TTRACK-0060](TASK-TTRACK-0060.md) Read change markers once per tracker
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
