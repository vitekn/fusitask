# Report broken cards from ttrack.py without options

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0046 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-11 (minor) of the code review.

`ttrack.py` without options stops at the first broken card with a traceback. Its error handling is commented out, `failures` is always 0, and `ents` is never used.

### Implementation

1. In the default mode of `ttrack.py`, catch `ValueError`, `OSError`, and `subprocess.CalledProcessError` around loading and writing each card. Print the card's path, ID, and error to stderr, count the failure, and continue.
2. Delete `ents` and the commented-out lines. Return 1 when a card failed.
### Tests

- With one broken card and one valid card, the command prints the broken card's path and error without a traceback, writes the valid card, and exits with 1.
### Delivery

The default mode reports every broken card in one run.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
