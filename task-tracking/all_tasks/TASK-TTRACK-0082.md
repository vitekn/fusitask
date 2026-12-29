# Update an old git publish command from the hook

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0082 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Before [TASK-TTRACK-0077](TASK-TTRACK-0077.md), the installer saved `git publish` as a shell command in the Git config of each clone. A pull brings the new `git-store/` but does not change that config, so `git publish` keeps the old behavior until the user runs the installer again. The hook already runs the pulled code. Let it replace the old command.

### Implementation

1. In `ttrack_git/hooks.py`, add `publish_alias()`, which returns the current `alias.publish` value: this Python and the package's `ttrack.py --publish`. Use it in `install-hooks.py` too.
2. In `pre_commit()`, before the cards are read, compare the local `alias.publish` with the text of the old command. Only when they are equal, set the current value and print `ttrack: updated git publish`. Leave a missing or different command as it is.
3. When Git cannot read or save the setting, print a warning and continue with the commit.
4. Update `CHANGELOG.md`, the readmes, and `technical-specification.md`, which say to run the installer again.
### Tests

In `tests/test_install_hooks.py`:

- A clone with the old command runs `git publish` after another clone published. The push is rejected as before, the command is updated, and the next `git publish` pushes both changes.
- A commit leaves a changed command as it is, and does not add a missing one.
- A commit succeeds with a warning when the Git config is locked.
### Delivery

After pulling the new `git-store/`, the next `git commit` or `git publish` updates the command. That `git publish` still finishes the old way.
### Notes

A migration in `code_migration/` cannot do this. It runs once, in the commit that upgrades the tracker, and the Git config belongs to each clone.
## Epics
- [EPIC-TTRACK-0012](../all_epics/EPIC-TTRACK-0012.md)
## Depends on
- is blocked by [TASK-TTRACK-0077](TASK-TTRACK-0077.md) Run git publish from ttrack.py and make it repeatable
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
