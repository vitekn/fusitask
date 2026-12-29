# Take in published changes before git publish commits

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0078 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

A user who only runs `git publish` has uncommitted edits and no unpublished commits. Bring the branch up to date before committing them, so the hook applies the edits to the current cards and numbers drafts after the published ones.

### Implementation

1. In `publish()`, before `git add -A` and only when `origin` is set, run `git fetch origin`. If it fails, stop before anything is staged or committed.
2. Continue without an update when `refs/remotes/origin/<branch>` does not exist, or is an ancestor of `HEAD`.
3. When `HEAD` is an ancestor of `origin/<branch>`, run `git rebase --autostash origin/<branch>`, which moves the branch forward and puts the uncommitted edits back.
4. When both have commits of their own, stop before staging, with the edits untouched. Name `git rebase --autostash origin/<branch>` and then `git publish`. `git pull` would need an upstream branch, which `git push origin HEAD` does not set.
5. `git rebase` exits with status 0 even when the edits conflict on their way back. Compare `git rev-parse refs/stash` before and after it. When it changed, stop and tell the user to resolve the marked files, `git add` them, run `git stash drop`, and run `git publish` again.
6. Update the same guides as [TASK-TTRACK-0077](TASK-TTRACK-0077.md), and the "Share your work" section of `workflows.md`. Say that `git publish` needs the remote, and that `git commit` saves work offline.
### Tests

In `e2e/test_combined_changes.py`, with two clones:

- Both rename different cards, and the second `git publish` succeeds without further commands. This replaces the rejected push scenario.
- Both add a draft task. The second publish gives its draft the next number, and `ttrack.py --check` passes.
- Both rename the same task. The second publish stops with the conflict markers in the card and commits nothing. After the commands it names, `git publish` pushes the chosen title.
- With an unreachable `origin`, the publish fails, makes no commit, and keeps the edits.
- With an unpublished commit and a moved branch, the publish stops, and the commands it names publish both the commit and the edits.
### Delivery

`git publish` takes in what others published, then commits and pushes. Only a user with unpublished commits of their own still rebases by hand.
### Notes

A push can still be rejected when another one lands between the fetch and the push. The commit then counts as unpublished, as in step 4.
## Epics
- [EPIC-TTRACK-0012](../all_epics/EPIC-TTRACK-0012.md)
## Depends on
- blocks [TASK-TTRACK-0079](TASK-TTRACK-0079.md) Replay unpublished commits through the hook
- is blocked by [TASK-TTRACK-0077](TASK-TTRACK-0077.md) Run git publish from ttrack.py and make it repeatable
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
