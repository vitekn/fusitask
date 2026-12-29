# Apply card changes from the pre-commit hook and stage the tracker

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0023 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Run the card comparison and the checker from Git's `pre-commit` hook, as [§9](../../docs/technical-specification.md#9-native-git-and-client-hooks) describes, so an ordinary `git commit` applies and stages tracker edits.

### Implementation

1. Add `ttrack_git/hooks.py` with `pre_commit() -> int`. Resolve the Git root with `git rev-parse --show-toplevel` and the tracking root from `git config --local --get ttrack.trackingRoot`, relative to the Git root. Without the setting, report that the hooks need `install-hooks.py`.
2. Reject unmerged paths, symlinks, and submodules in the tracker data directories: `CONFIG`, `all_tasks`, `all_epics`, `all_sprints`, `all_users`, `projects`, and `archive`. Check the index with `git ls-files --stage` and the working tree.
3. Run `sync_card_changes` and then `validate_cards` on the tracking root. Print each error with its file and line to stderr and return 1. Cards already written stay in the working tree.
4. Stage the data directories with `git add -A --` limited to those paths under the tracking root. Leave the index entries of every other path as they are.
5. Add `prepare_commit_msg(message_file, source) -> int`. When Git passes no source and the message has no content outside comments, write `<user>-<date>` from Git's `user.name`, with spaces replaced by underscores, and the UTC date.
6. Add the executable entry scripts `product/git-store/hooks/pre-commit` and `product/git-store/hooks/prepare-commit-msg`. They put `ttrack_git/src` on `sys.path` and call `hooks.py`. Until [TASK-TTRACK-0024](TASK-TTRACK-0024.md) ships, enable them with `git config core.hooksPath` and `git config ttrack.trackingRoot`.
### Tests

Use temporary Git repositories with `core.hooksPath` set to the hooks directory.

- Committing a task status change commits the task and the sprint row in its new group.
- In an embedded tracker, the hook stages only the tracker data. A partly staged source file keeps its index entry, and unstaged product code stays unstaged.
- A broken card blocks the commit with its file and line. After the fix, the next commit succeeds and the cards written earlier do not change.
- An unmerged path, a symlink, and a submodule in a data directory block the commit.
- `prepare-commit-msg` writes the default message only when the user gave none.
### Delivery

Contributors can enable the hooks by hand. `--compare` remains for checkouts without hooks.
## Epics
- [EPIC-TTRACK-0005](../all_epics/EPIC-TTRACK-0005.md)
## Depends on
- blocks [TASK-TTRACK-0024](TASK-TTRACK-0024.md) Install the client hooks with --tracking-root
- blocks [TASK-TTRACK-0025](TASK-TTRACK-0025.md) Classify changes into logical actions and check grants
- blocks [TASK-TTRACK-0026](TASK-TTRACK-0026.md) Document the hook workflow and refresh the skill
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
