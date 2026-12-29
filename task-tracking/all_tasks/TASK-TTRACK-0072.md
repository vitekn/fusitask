# Build and change epic trees

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0072 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Build a parent with three children and change it from both sides, as "Epic trees" in `docs/format.md` describes.

### Implementation

1. Run by hand on `seed()`'s tracker, with two more epics in `FOO` and one in `BAR`: give an epic three children from its `## Linked epics`; nest, move, and lift rows in the project's `## Epics`; swap a parent and child; rename the parent. Make the first attempt at a second parent, a cycle through the `BAR` epic, and a row below an unindented note, and fix each from the message.
2. Add `e2e/test_epic_trees.py`: each publish keeps the project rows, with titles, and both epics' `## Linked epics` in step, and each mistake fails at its row and pushes nothing.
3. Commit a flat project list with `--no-verify`, then check that `ttrack.py --check` reports each misplaced row and passes once the rows are moved.
### Tests

- Each tree scenario passes, or fails with a report of the step whose rows or message differ.
### Delivery

The suite proves the project tree and the epic cards stay in step whichever side a user edits.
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
