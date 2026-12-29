# Report card names that differ only in case

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0043 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-10 (minor) of the code review.

IDs compare in uppercase, so `ObjectStorage` returns the first profile for both `Ana_Silva.md` and `ana_silva.md`. The second file is never read, and `validate_cards()` reports nothing even when it is broken. [§4](../../docs/technical-specification.md#4-storage-and-document-grammar) says to reject case-folding collisions.

### Implementation

1. In `validate_cards()`, compare the case-folded card paths before reading them. Report each path that repeats an earlier one, name both files, and skip the repeated one.
2. Add the check to the lists in `CONTRIBUTING.md` and `product/git-store/README.md`.
### Tests

- A tracker with `Ana_Silva.md` and `ana_silva.md` gives one diagnostic that names both files.
- Adding the second profile stops the commit. Removing it lets the commit pass.
### Delivery

A commit can no longer add a profile that shadows another one.
### Notes

A tracker that already committed both files is refused until one is removed. Ordinary commits refuse a missing committed card, so that removal needs `git commit --no-verify`.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
