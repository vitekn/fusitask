# Change an epic's parent by moving its row in the project

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0063 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Moving a row in the [project's epic list](../all_epics/EPIC-TTRACK-0009.md) should change the epic's parent, as moving a sprint's row changes its state.

### Implementation

1. Add `sync_project_epics(project, old, new)` in `sync/links.py` and register it for `ProjectEntity` under `"Epics"` in `_LINK_HANDLERS` (`sync/dispatch.py`).
2. Read each row's parent from the old and new links. Handle an epic of this project that is in the new list when its parent changed:

   | New place | Effect |
   | --- | --- |
   | Under another epic | That epic becomes the parent |
   | Top level, and the old parent is still listed | The epic has no parent |
   | Top level, and the old parent is no longer listed | The parent stays |

3. Compare with the `has parent` row in the child's `linked_epics`. When it already names the new parent, or the row is at the top level and the named parent is not listed, change nothing. When it names a parent that is neither the old nor the new one, raise `ParseError` at the project row.
4. Otherwise replace the `has parent` row in the child, remove the bare child row from the old parent, and add one to the new parent with `EpicRelationshipLink.from_epic_id`.
5. Raise `ParseError` at the project row when the child and the new parent are already linked with another role, such as `blocks`.
6. Add the edit to "Nest an epic" in the starter's `docs/workflows.md`, and to `docs/format.md`, the "Epic trees" section of `technical-specification.md`, and the task-tracker skill.
### Tests

- Indenting a row under an epic writes the `has parent` row in the child and the bare row in the parent. Moving the row back to the top level removes both.
- Moving a row with its own children changes only that row's parent.
- Swapping a parent and its child in one change reverses the link without a cycle error.
- Removing a parent's row and moving its children to the top level keeps their `has parent` rows.
- Making the same change in the epic card and the project is accepted. Naming another parent in the epic card is reported at the project row.
- Reordering siblings and editing notes change no epic card, and a second run changes nothing.
### Delivery

A contributor can arrange the epic hierarchy in the project card, and the commit updates the epic cards.
### Notes

A cycle that passes through another project's epics is reported by the tree check in `validate_cards`, after the cards are written.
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
