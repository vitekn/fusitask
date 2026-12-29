# Renumber unpublished cards whose number is taken

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0080 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Two people who each commit a new task, epic, or sprint get the same next number, so the rebase in `git publish` stops with an add/add conflict between two unrelated cards. Keep the published card and give the unpublished one the next free number. The number did not exist at the merge base, so every mention of it in an unpublished commit names the unpublished card.

### Implementation

1. In a new `ttrack_git/renumber.py`, list the cards that the unpublished commits add in `all_tasks/`, `all_epics/`, and `all_sprints/` since the merge base. Give them the numbers after the highest live or archived one in `origin/<branch>`, for each project and kind, in their current order. The hook places new cards the same way, so moving only the colliding card past our other new cards would have the hook number it again. Skip a card with the same path and content in `origin/<branch>`. Print `ttrack: renumbered <old ID> to <new ID>`.
2. In `_update()` in `publish.py`, first commit the uncommitted edits through the hook in these cases, and otherwise continue as in [TASK-TTRACK-0079](TASK-TTRACK-0079.md):
   - A committed card changes its number. The rebase would put an edit of it into the published card.
   - An uncommitted new card has the path of a published one. `git rebase --autostash` refuses to overwrite it when it is untracked, and conflicts when it is staged.
   - There are unpublished commits and untracked tracker files. The hook would add these files to the first replayed commit, and a draft there would take the number of a later commit's card.
3. Then list the added cards again, because this commit can number drafts.
4. Rewrite the commits from the merge base to `HEAD`, oldest first, in a temporary index (`GIT_INDEX_FILE`) with `write-tree` and `commit-tree`. Keep each message, author, and date. In each commit, change only the data files that differ from the merge base:
   - Move the card to its new path.
   - Replace the old ID wherever it stands as a whole ID, including in link paths and prose.
   - Remove the rows of the cards this branch added from `projects/<CODE>/readme.md` and `projects/<CODE>/sprints/*.md`. The hook adds them again during the replay. Left in place, they conflict with the rows of the published cards, even under different numbers. Put an epic row nested under a removed one back where the merge base has it, and the hook nests it again.
5. Move the branch to the rewritten commits with `git reset --keep`, then rebase as in TASK-TTRACK-0079.
6. Extend `recommit()` from TASK-TTRACK-0079. Before it commits, move the row of each sprint that the commit changes and `<upstream>` lacks to the project list its `FIELD_STATE` names. Without this, the hook refuses a commit that starts or closes the sprint, because its row is still in the previous list.
7. Update "Share your work" in `workflows.md`, which asks the user to turn such a new card into a draft, `CHANGELOG.md`, and "Concurrent IDs" in `technical-specification.md`, which asks the user to renumber with `git rebase -i` and to resolve sprints by hand.
### Tests

In `e2e/test_combined_changes.py`, with two clones and commits made with `git commit`:

- Both add a task with the same number. Ours is also linked from an epic and another task, and renamed in a later commit. After `git publish`, both tasks exist, every link of ours names the new number, the published card is unchanged, and `ttrack.py --check` passes.
- One clone adds one task and the other adds two in separate commits. The publish keeps all three with consecutive numbers, each listed once in the project.
- The published number is archived, and the unpublished commits contain a merge.
- A draft beside two unpublished commits with new tasks gets its own commit and the last number.
- A new card that is not committed yet, with a number the other clone published, gets the next number. This replaces the scenario where the user takes the number out by hand.
- An uncommitted edit of the colliding card ends up in the renumbered card.
- An epic with a taken number between a parent and a child keeps both and its place in the project's epic tree.
- An ID that only starts with the old number, such as `TASK-FOO-00041`, stays as it is.
- Both add a sprint with the same number, and the published one is running. Ours gets a task, starts, and closes in separate commits. The publish keeps each commit, ours is listed only in `completed.md` with its closure time, the task links the new number under `### Completed`, and the published sprint stays in `active.md`.
### Delivery

`git publish` resolves number collisions of tasks, epics, and sprints by itself and says which cards it renumbered.
### Notes

Commit messages keep the old number. `git rebase --abort` after a later conflict returns to the renumbered commits. A rebase run by hand still stops at the conflict.

Only numbers are resolved automatically. When both sides edit the same lines of a card, such as adding one task to two new sprints, Git stops and the user decides.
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
