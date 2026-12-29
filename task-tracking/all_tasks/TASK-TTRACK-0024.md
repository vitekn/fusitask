# Install the client hooks with --tracking-root

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0024 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Ship the Python installer from [First setup](../../docs/technical-specification.md#first-setup) for the hooks of [TASK-TTRACK-0023](TASK-TTRACK-0023.md).

### Implementation

1. Add `product/git-store/install-hooks.py --tracking-root <path>`. Resolve the Git root with `git rev-parse --show-toplevel` and read the path relative to it. Use the configured `ttrack.trackingRoot` when the option is omitted, and `.` on a fresh install.
2. Check that the path is inside the worktree, belongs to the same Git repository, and holds a `CONFIG/repository.md` that `configuration.py` loads. When the path is inside a submodule, tell the user to run the installer in that submodule.
3. Write the dispatcher scripts into `hooks/ttrack` under `git rev-parse --git-common-dir`. Each records the interpreter running the installer and the absolute path of `ttrack_git/src`. Set `core.hooksPath` and `ttrack.trackingRoot` in the repository-local config.
4. Keep existing hooks. Record a previous `core.hooksPath`, or the hooks directory when it has hooks other than samples, in `ttrack.previousHooksPath`, and run the previous hook first from each dispatcher. When the previous setting cannot be kept, report the conflict and change nothing. A repeated install reuses its own settings.
5. Print the installed version and the resolved tracking root.
### Tests

- A standalone tracker made from `starter/` installs with `--tracking-root .`, and the starter commits cleanly through the hooks. A fresh clone installs with the option omitted.
- An embedded tracker installs with `--tracking-root task-tracking`, and a commit in the host checkout runs the hook.
- A path inside a submodule is refused with the instruction. Installing inside the submodule works there.
- A repeated install changes nothing. An existing `pre-commit` hook still runs before the tracker hook.
### Notes

Check the `py -3` invocation on Windows by hand once. CI changes are out of scope.
## Epics
- [EPIC-TTRACK-0005](../all_epics/EPIC-TTRACK-0005.md)
## Depends on
- is blocked by [TASK-TTRACK-0023](TASK-TTRACK-0023.md) Apply card changes from the pre-commit hook and stage the tracker
- blocks [TASK-TTRACK-0026](TASK-TTRACK-0026.md) Document the hook workflow and refresh the skill
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
