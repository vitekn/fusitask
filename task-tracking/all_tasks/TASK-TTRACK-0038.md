# Compare cards with history when committing from a linked worktree

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0038 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-01 (blocker) of the code review.

Git exports `GIT_DIR` to hooks when a commit runs in a linked worktree. `pre_commit()` in `hooks.py` removes only `GIT_INDEX_FILE`, so each `git -C <tracker>` call takes the tracker directory for the top of the worktree and every card looks new. With the tracker in a subdirectory, reassigning a task from one user to another commits without an error and leaves the task in the first user's profile. Deleting a reserved heading, which the main checkout refuses, also passes.

### Implementation

1. In `pre_commit()`, remove `GIT_DIR` and `GIT_WORK_TREE` from `os.environ` together with `GIT_INDEX_FILE` before the first Git call, and restore all three in the `finally` block.
2. Keep passing only `GIT_INDEX_FILE` to the final `git add`. Git finds the linked worktree from the working directory.
3. Update the comment above the removal to name the three variables and why card reads must not inherit them.
### Tests

- In `tests/test_hooks.py`, commit from a linked worktree with the tracker in a subdirectory. Reassigning a task moves its link from the old profile to the new one, and `git status` is clean afterwards.
- In the same worktree, deleting a reserved heading and changing a committed card's ID are refused.
- With the tracker at the Git root of a linked worktree, changing the role of an existing dependency is accepted and updates the other task.
- `git -c ttrack.account=<ID> commit` still completes a draft comment.
### Delivery

Commits from linked worktrees apply the same changes and checks as commits from the main checkout.
### Notes

Do not remove every variable that `git rev-parse --local-env-vars` lists. That also drops settings passed with `git -c`, such as `ttrack.account`.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- blocks [TASK-TTRACK-0044](TASK-TTRACK-0044.md) Refuse a tracking root outside the repository in every command
- blocks [TASK-TTRACK-0047](TASK-TTRACK-0047.md) Run Git through one module
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
