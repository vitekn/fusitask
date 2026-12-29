# Update the project's epic tree when an epic's parent changes

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0062 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Adding or removing a child under `## Linked epics` leaves the [project's epic list](../all_epics/EPIC-TTRACK-0009.md) unchanged.

### Implementation

1. Add `EpicTreeSection.place(epic_id, parent_id)`. Move the epic's row and everything nested in it to the end of the parent's children, or to the end of the list when `parent_id` is None or is not listed. Shift the indentation of the moved lines by the same amount, so the row starts two columns inside its parent. Change nothing when the row already has that parent or the epic is not listed. Parse the text again after a move.
2. Add `place_in_project(epic)` in `sync/cards.py`. Load the card of the epic's own project, if it exists, and place the epic under the parent in its `has parent` row in `linked_epics`.
3. Call it at the end of `sync_linked_epics` (`sync/links.py`) for the epic and each linked epic it updated.
4. In `add_epic_to_project`, after adding a new epic's row, call it for the epic and for each child in its `linked_epics`. This covers a new parent of listed epics and a new child.
5. Raise `ParseError` at the project row when the same change nested it under a different parent: the row is nested in the file, its parent is neither the card's nor the one the change replaces, and the row or its parent row has changed lines. The replaced parent is excluded because an earlier card in the same commit can rewrite these lines, such as for a new title.
6. State in the starter's `docs/format.md` and `docs/workflows.md`, the "Epic trees" section of `technical-specification.md`, and the task-tracker skill that the commit updates the project's tree.
### Tests

- Adding a child from the parent's card, or a parent from the child's card, moves the child's row with its own children under the parent.
- Moving a child to another parent in one change works with the old parent before and after the new one in path order.
- Removing the link moves the row to the top level.
- A new epic with a parent is listed under it. A new epic that names two listed epics as children gets both rows nested under it.
- A parent in another project leaves the row at the top level, unless that parent is listed too.
- A moved row and its children keep their titles. Notes and sibling order stay as written, and a second run changes nothing.
- A project row nested under one parent and a card that names another are reported at the project row.
### Delivery

Editing `## Linked epics` updates the project's tree on commit. Nesting a row by hand still changes no epic card until [TASK-TTRACK-0063](TASK-TTRACK-0063.md).
## Epics
- [EPIC-TTRACK-0009](../all_epics/EPIC-TTRACK-0009.md)
## Depends on
- is blocked by [TASK-TTRACK-0061](TASK-TTRACK-0061.md) Read the nested epic list and show epic titles
- blocks [TASK-TTRACK-0064](TASK-TTRACK-0064.md) Check the project's epic tree against the epic cards
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
