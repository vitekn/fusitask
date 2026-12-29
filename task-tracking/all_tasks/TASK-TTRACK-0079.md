# Replay unpublished commits through the hook

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0079 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Git replays commits in a rebase without the `pre-commit` hook. Let `git publish` rebase unpublished commits and commit each one again through the hook, which compares it with its new parent. The hook then writes the other end of a link that a conflict resolution changed, moves a task to the right group of a sprint started meanwhile, and refuses a change the published cards no longer allow.

### Implementation

1. In `publish()`, replace the stop for a branch and `origin/<branch>` that both have commits. Run the rebase from [TASK-TTRACK-0078](TASK-TTRACK-0078.md) with `--exec` and a new `ttrack.py --recommit <upstream>` mode, where `<upstream>` is `origin/<branch>`. Unless `<upstream>` contains `HEAD`, it runs:

   ```sh
   git reset --quiet --soft HEAD^ && git commit --quiet --allow-empty -C ORIG_HEAD
   ```

   `git reset` stores the replayed commit in `ORIG_HEAD`, and `-C` keeps its message, author, and date. The first condition skips a commit that Git dropped because it is already published. Without it, the command would rewrite the published commit.
2. When the rebase stops, return its status and name the commands for the case:
   - Unmerged files: resolve them, `git add`, `git rebase --continue`, `git publish`.
   - The hook refused the commit: fix the card, `git commit -a -C ORIG_HEAD`, `git rebase --continue`, `git publish`. Git's own message leaves out the commit, `git rebase --continue` alone fails, and the `git commit --amend` it then suggests would change the published commit. Print the commands from `--recommit`, so they also appear when `git rebase --continue` reaches the next commit, and from a `git publish` in this state.
   - Both: `git rebase --abort` returns to the state before the publish.
3. Update the guides: `git publish` replaces `git pull --rebase` and `git push`, and `ttrack.py --check` is for a rebase run by hand or commits made without the hooks. In `technical-specification.md`, describe the replay in section 9 and add it to the status of milestone E.
### Tests

In `e2e/test_combined_changes.py`, with two clones and commits made with `git commit`:

- Both add a different task to one epic, and the conflict resolution keeps only one row. After `git rebase --continue`, the other task no longer lists the epic.
- One clone starts a sprint. The other has two commits that move a task in it to `IN_PROGRESS` and then `DONE`, with `transitions` that refuse the direct step. The publish keeps both commits, and the task is under `### DONE`.
- One clone completes a sprint, and the other has a commit that adds a task to it. The publish stops at the sprint card. After the commands it names, `git publish` pushes the fixed commit. In a second run, `git rebase --abort` restores the branch.
- Both make the same change, and one has a second commit. The publish keeps the published commit's ID and pushes only the second.
- The replayed commits keep their author, date, and message, and `ttrack.py --check` passes after each successful publish.
### Delivery

`git publish` is the only command needed to share work, with or without unpublished commits. It checks each of them against the published cards without reading the whole tracker.
## Epics
- [EPIC-TTRACK-0012](../all_epics/EPIC-TTRACK-0012.md)
## Depends on
- is blocked by [TASK-TTRACK-0078](TASK-TTRACK-0078.md) Take in published changes before git publish commits
- blocks [TASK-TTRACK-0080](TASK-TTRACK-0080.md) Renumber unpublished cards whose number is taken
- blocks [TASK-TTRACK-0081](TASK-TTRACK-0081.md) Continue a stopped git publish by running it again
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
