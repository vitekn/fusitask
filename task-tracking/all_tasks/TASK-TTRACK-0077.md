# Run git publish from ttrack.py and make it repeatable

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0077 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

`git publish` is a shell one-liner, `PUBLISH_ALIAS` in `product/git-store/install-hooks.py`. After a rejected push, `git commit` finds nothing to commit and fails, so the alias never reaches `git push`. During a stopped rebase, its `git add -A` marks unresolved files as resolved. Move the steps to Python and fix both.

### Implementation

1. Add `ttrack_git/publish.py` with `publish(git_root: Path) -> int`, which returns the exit status and stops at the first command that fails:
   1. Refuse when `HEAD` is detached, as during a rebase, or when `git ls-files --unmerged` lists files. Name the commands that continue: `git add` and `git rebase --continue`, or `git add` alone.
   2. Run `git add -A`.
   3. Commit with the message `update from <user.name> at <UTC time>`, only when `git diff --cached --quiet` reports staged changes.
   4. Run `git push origin HEAD` when the `origin` remote is set, also without a new commit.
2. Run the commit and the push with `subprocess.run` and inherited output, so the hook's messages and Git's progress appear as they do today. Use `run_git` for the queries.
3. Add the `--publish` mode to `ttrack.py`. Like `--compare`, skip `check_code_version`, because the commit migrates an older tracker.
4. In `install-hooks.py`, set `alias.publish` to `!<python> <git-store>/ttrack.py --publish`, with both absolute paths quoted as in the hook scripts. Delete the shell function.
5. Update the comment and `--publish` help in `install-hooks.py`, the `git publish` paragraphs in `product/tracker-repo/README.md` and `product/git-store/starter/docs/workflows.md`, `product/git-store/README.md`, and `CHANGELOG.md`. Say that an existing clone runs the install command once more to get the new command.
### Tests

- In `tests/test_install_hooks.py`: the existing publish test passes, also with a space in the repository path; a commit made with `git commit` is pushed by `git publish` with a clean working tree; publishing with nothing to commit or push exits with status 0.
- A publish during a stopped rebase, and one with an unmerged file on a branch, exits with status 1, leaves the index as it was, and pushes nothing.
- In `e2e/test_combined_changes.py`: after the rejected push and `git pull --rebase`, `git publish` pushes the commit.
### Delivery

`git publish` commits what changed, if anything, and always pushes what is unpublished. When the shared branch has moved, the push is still rejected, and the user still runs `git pull --rebase` first.
## Epics
- [EPIC-TTRACK-0012](../all_epics/EPIC-TTRACK-0012.md)
## Depends on
- blocks [TASK-TTRACK-0078](TASK-TTRACK-0078.md) Take in published changes before git publish commits
- blocks [TASK-TTRACK-0082](TASK-TTRACK-0082.md) Update an old git publish command from the hook
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
