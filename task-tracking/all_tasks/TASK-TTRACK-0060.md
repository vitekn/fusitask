# Read change markers once per tracker

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0060 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Finding R-15 (minor) of the code review.

Reading one card starts about three Git processes to find its changed lines. Validating 400 cards starts 1,215 processes and takes 2.9 s. Applying 400 changed cards starts 2,438 and takes 6.7 s. The live tracker, with 52 cards, takes 0.45 s.

### Implementation

1. In `git.py`, add a function that returns the changed lines of every file under a tracking root from one `git diff --unified=0 HEAD` and one `git ls-files --others`. Mark a new or ignored file as changed throughout, as now.
2. Let `ObjectStorage` call it on the first card read and keep the result. Pass each card's markers from the store through `Document` to `DocumentText`.
3. In `ObjectStorage.sync()`, forget the markers of the files it wrote. Read those files with `changed_lines()` when they are loaded again.
### Tests

- Validating 10 cards and 40 cards starts the same number of Git processes.
- Staged, unstaged, untracked, and ignored cards get the same markers as before.
- A card that an earlier card's change rewrote has its new lines marked when it is compared.
### Delivery

The time spent on Git during a check no longer grows with the number of cards.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- is blocked by [TASK-TTRACK-0047](TASK-TTRACK-0047.md) Run Git through one module
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
