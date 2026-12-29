# Change several cards in one publish

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0074 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Edit several cards before one `git publish`, as a user does between publishes, and check the combined result, the recovery from an error midway, and changes arriving from another clone.

### Implementation

1. Run by hand on `seed()`'s tracker: in one publish, rename a task, change its status, reassign it, move an epic's row in the project, and add a comment to another task. Then edit three cards where the middle one, by path order, holds a broken link; publish, fix it from the message, and publish again. Then edit both ends of a link so that they disagree.
2. In a second clone set up as the README says, publish a change, and in the first clone publish another one so that the push is rejected; follow the README to `git pull --rebase` and push. Commit a broken card in the second clone with `--no-verify`, pull it into the first, and run `ttrack.py --check`.
3. Add `e2e/test_combined_changes.py` for each case: the combined publish writes every affected card once and in agreement; the failed publish names the broken card, keeps the cards written before it, pushes nothing, and the next publish completes; the disagreeing ends fail at the edited row; `--check` reports the pulled card with status 1.
### Tests

- Each combined scenario passes, or fails with a report of the step whose cards or message differ.
### Delivery

The suite proves that edits made together, an error midway, and changes from other clones end in agreeing cards.
## Epics
- [EPIC-TTRACK-0011](../all_epics/EPIC-TTRACK-0011.md)
## Depends on
- is blocked by [TASK-TTRACK-0070](TASK-TTRACK-0070.md) Create each kind of card from its template
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
