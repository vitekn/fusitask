# Supply the default commit message when commit.verbose is set

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0045 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-09 (minor) of the code review.

With `commit.verbose`, Git adds the diff to the message file below a scissors line. `prepare_commit_msg()` takes the diff for a message the user wrote and adds nothing, so `git commit` without a message aborts as empty.

### Implementation

1. In `prepare_commit_msg()`, look for a user message only in the text before Git's scissors line, `------------------------ >8 ------------------------`. Write the default message above the unchanged file text, as now.
### Tests

- With `commit.verbose` set and `GIT_EDITOR=true`, a commit without a message gets the `<user>-<date>` message, and the message holds no diff.
- A message the user wrote above the scissors line is kept.
### Delivery

The default commit message no longer depends on the user's Git settings.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
