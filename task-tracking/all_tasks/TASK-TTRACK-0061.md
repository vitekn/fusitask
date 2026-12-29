# Read the nested epic list and show epic titles

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0061 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

`ProjectCard` keeps `## Epics` as text, so the nesting in a [project's epic list](../all_epics/EPIC-TTRACK-0009.md) is never read, and a new epic is listed by ID without its title.

### Implementation

1. Add `EpicTreeSection` in `model/sections/epic_tree_section.py`. Parse the section's own text with `MarkdownIt` from `markdown-it-py`, already a dependency, and use its `list_item_open` tokens for nesting and line ranges.
2. For each list item whose first line names an epic ID, keep its `EpicLink`, its parent, and its line range. The parent is the nearest enclosing item that names an epic, or None. Ignore items without an epic ID, prose, and fenced code.
3. Raise `ParseError` at the second row that names the same epic.
4. Set `section.parsed_links` to the links in written order, so `compare_card_items` compares the list and `validate_cards` checks its targets. `EpicLink` keeps the source line with its indentation, so indenting a row counts as a change.
5. Create the section as `epic_section` in `ProjectCard.__init__`, and expose it on `ProjectEntity`.
6. In `ProjectEntity.write()`, rewrite the first line of each epic row as its own indentation and bullet followed by `[EPIC-ID](path) Title`, with the title of the target card. Keep every other line as written.
7. In `ProjectEntity.add_card`, add a new epic's row in the same form. Task rows keep the ID alone.
8. In `sync_epic_title` (`sync/cards.py`), also load the card of the epic's own project, if it exists, so a renamed epic's row is written with the new title.
9. Describe the nested list and its titles in the project sections of the starter's `README.md` and `docs/format.md`, and in §4 and "Epic trees" of `technical-specification.md`. Add `EpicTreeSection` to `architecture.md`.
### Tests

- A three-level list gives each epic its parent. Tabs, `*` and `+` bullets, blank lines, and an item without an epic ID between two levels give the nesting that Markdown renders.
- A row indented by one space is a sibling of the row above it, not a child.
- Rows written as `- EPIC-FOO-0002`, without a title, or with an old title get the full link and current title, and keep their indentation and bullet.
- Writing a project card with complete nested rows, notes, and CRLF endings changes nothing.
- A new epic is listed with its title. Renaming an epic updates its row in its project, and a second run changes nothing.
- A second row for the same epic is reported at that row.
- `validate_cards` reports a row that names a missing epic or whose path leads to another card.
### Delivery

The project's epic list shows current titles. Rows without a title get one the next time a commit writes the project card. Nesting still changes no epic card. A commit now refuses a project epic list with a duplicate row, a missing epic, or a wrong path.
### Notes

A row for another project's epic gets its current title only when this project's card is written, not when that epic is renamed.
## Epics
- [EPIC-TTRACK-0009](../all_epics/EPIC-TTRACK-0009.md)
## Depends on
- blocks [TASK-TTRACK-0062](TASK-TTRACK-0062.md) Update the project's epic tree when an epic's parent changes
- blocks [TASK-TTRACK-0063](TASK-TTRACK-0063.md) Change an epic's parent by moving its row in the project
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
