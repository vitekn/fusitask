# Refuse an epic row whose indentation differs from its nesting

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0068 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

A blank line and an unindented note between a parent's row and its indented child row end the Markdown list, so the child is read at the top level while its text still looks nested. Adding or removing such a note changes the epic's parent without changing any row's text, so the commit never passes the change to `sync_project_epics`, and the epic cards keep the old parent.

```markdown
- [EPIC-FOO-0005](../../all_epics/EPIC-FOO-0005.md) Parent

A note without indentation

  - [EPIC-FOO-0006](../../all_epics/EPIC-FOO-0006.md) Child, read at the top level
```

Require each row's indentation to match its nesting, two spaces per level, as the format guide already says. Then only a change to a row's text can change the nesting.

### Implementation

1. In `EpicTreeSection._parse` (`epic_tree_section.py`), keep each row's column: where the text of the enclosing list item starts, epic row or not, or 0 at the top level. This is two spaces per level under `- ` rows, and three under a numbered row, where `place()` writes a moved row.
2. In `EpicTreeSection.check()`, report a row whose leading spaces, with tabs expanded, differ from its column. Name the expected indentation and the fix: indent the text above the row to the rows around it, or move it below the nested rows.
3. Update "Epic trees" in the starter's `docs/format.md` and in `technical-specification.md`, and the rules of [EPIC-TTRACK-0009](../all_epics/EPIC-TTRACK-0009.md): a row indented other than two spaces per level is an error, and notes inside the tree are indented to the level of the rows around them.
### Tests

- A blank line and an unindented note between a parent's row and its child's row are refused at the child's row, and the commit writes no card.
- The same note indented two spaces, a note directly below a row, and a note after the nested rows pass and keep the parent.
- A row indented four spaces under a top-level row is refused.
- A row nested under a list item that names no epic needs that item's level too: four spaces under the item's two.
- The live tracker passes.
### Delivery

Every change to the nesting of a project's epic rows changes a row's text, so the commit passes it to `sync_project_epics` and writes both epic cards. A card that already holds a misindented row is refused when the project card is next written, and `ttrack.py --check` reports it.
## Epics
- [EPIC-TTRACK-0009](../all_epics/EPIC-TTRACK-0009.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
