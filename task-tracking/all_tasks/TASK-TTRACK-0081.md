# Continue a stopped git publish by running it again

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0081 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

When `git publish` stops, the user edits the card and then runs up to three Git commands before the next `git publish`. Let `git publish` run them, so that fixing the card and running it again is enough. Git already keeps the state of the stop: the rebase in `rebase-merge/`, the refused commit in `ORIG_HEAD`, and conflicting edits in the newest stash entry. No state file is needed.

### Implementation

1. At the start of `publish()`, recognize a stop of an earlier `git publish`:
   - Its rebase is in progress: `rebase-merge/done` or `rebase-merge/git-rebase-todo` has an `exec` line with `--recommit`.
   - Its rebase finished, and the edits conflict: there are unmerged files, the newest stash entry is labeled `autostash`, and it holds the same version of each of them.
2. Refuse while a file still needs the user, and change nothing:
   - It is unmerged and contains conflict markers.
   - It is unmerged without markers that show whether the user has decided: one side deleted it, it is binary, or it is missing. Ask for `git add` or `git rm`.
3. Otherwise, run `git add -u` and finish the stop:
   - Conflicting edits: `git stash drop`.
   - A refused commit, where `ORIG_HEAD^` is `HEAD`: `git commit --allow-empty -C ORIG_HEAD`, then `git rebase --continue`.
   - A conflicting commit: `git rebase --continue`.

   Run `git rebase --continue` without opening an editor, and report a further stop like the first one. Then go on with the usual update, commit, and push.
4. Replace the commands in the stop messages with "run git publish again", and keep `git rebase --abort` for the two stops with an unpublished commit.
5. Leave a merge or rebase that the user started as it is: `git publish` refuses its unmerged files and a detached `HEAD`.
6. Update "Share your work" in `workflows.md`, the two readmes that describe `git publish`, and `technical-specification.md`.
### Tests

With two clones, in `e2e/test_combined_changes.py`:

- Each of the three stops finishes after an edit of the card and `git publish`. The commit keeps its message, uncommitted edits come back, and no stash entry is left.
- `git publish` before the edit stops again with the same message and changes nothing.
- An unpublished commit and the uncommitted edits both conflict. Each stop needs only an edit and `git publish`.

In `tests/test_install_hooks.py`:

- One clone deletes a file that an unpublished commit of the other changes. `git publish` asks for `git add` or `git rm`, and finishes after it.
- `git publish` leaves a merge, a rebase, and a `git stash pop` that the user started as they are when they conflict.
### Delivery

After any stop, the user fixes the files that `git publish` names and runs it again.
### Notes

A user who runs `git add` on conflicting edits by hand keeps Git's copy of them in `git stash list`, because the unmerged files that identify it are gone.
## Epics
- [EPIC-TTRACK-0012](../all_epics/EPIC-TTRACK-0012.md)
## Depends on
- is blocked by [TASK-TTRACK-0079](TASK-TTRACK-0079.md) Replay unpublished commits through the hook
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
