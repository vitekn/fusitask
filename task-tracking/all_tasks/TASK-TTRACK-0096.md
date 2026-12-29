# Rename staged drafts in the index of the commit in progress

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0096 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | IN_PROGRESS |

## Description

On Windows and macOS, `git commit -a` and `git commit -- <path>` refuse a staged draft whose name changes only in case, such as the profile `ana_silva.md`. The error says that `index.lock` exists and suggests that another Git process is running. Plain `git commit` works.

The hook calls `unstage()` before such a rename, because Git keeps the staged spelling where the file system ignores case. `without_hook_environment()` removes `GIT_INDEX_FILE`, so `unstage()` changes the normal index. These two commands lock that index and commit from another one.

### Implementation

1. In `pre_commit()`, work out the absolute path of the commit's index from the inherited `GIT_INDEX_FILE` before the first read of the index, as the staging step does now. Use it for every command that reads or changes the index of the tracker: in `_blocked_paths()`, `_configuration_changed()`, `uncommitted_files()`, `changed_card_paths()`, `_get_workflow_migration()`, `changed_files()`, `unstage()`, and the final `git add`. For `git commit -- <path>`, keep reading the normal index: the index of that commit lacks the other staged changes, so a staged move of a card would look like a new draft.
2. Keep that index away from `historical_tracking_root()` and from reads in its checkout. `git worktree add` writes the files of its own commit into the index that `GIT_INDEX_FILE` names, so staged changes would be lost.
3. Refuse such a rename in `git commit -- <path>`, before the hook writes the draft, and say to run `git commit` without paths. Git locks the normal index during this kind of commit and leaves it as it was, so the old spelling would stay staged. Git names the index of such a commit `next-index-<PID>.lock`.
### Tests

Run these where the file system ignores case. The `unit` job does so on Windows and macOS.

- With `ana_silva.md` staged, `git commit -am` commits only `Ana_Silva.md` and leaves nothing to commit. A staged task draft whose name changes only in case gives the same result.
- `git commit -m <message> -- task-tracking` with `ana_silva.md` staged is refused with the new message. The file and the index stay as they were, and plain `git commit` then succeeds.
- `git commit -m <message> -- <source file>` with a staged move of a card is refused, and the moved card keeps its name.
- `git commit -am` with a staged source file and an edited card commits both, with the card's changes applied.
### Delivery

`git commit -a` places every staged draft on Windows and macOS. `git commit -- <path>` says what to run instead.
### Notes

A trial in a scratch repository confirmed how Git behaves in steps 1 to 3. It did not run the tracker's hook.
## Epics
## Depends on
- is blocked by [TASK-TTRACK-0086](TASK-TTRACK-0086.md) Run the tests on Windows and macOS
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
