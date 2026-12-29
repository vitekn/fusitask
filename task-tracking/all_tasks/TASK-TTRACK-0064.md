# Check the project's epic tree against the epic cards

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0064 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

A merge, a commit without the hooks, or a flat list from before this epic can leave the [project's epic list](../all_epics/EPIC-TTRACK-0009.md) and the epic cards in disagreement.

### Implementation

1. In `validate_cards` (`validate.py`), keep the epic tree of each project card. After all cards are read, compare it with the parents in `parent_rows`.
2. For each listed epic of the project, the expected parent is its parent epic when that epic is listed too, otherwise none. Report a difference at the project row and name where the row belongs: under the parent's ID, or at the top level.
3. Pass an epic that the project does not list, and skip the rows of other projects' epics.
4. Add the check to the starter's `docs/format.md`, "Epic trees" in `technical-specification.md`, and the lists of checks in `CONTRIBUTING.md` and `product/git-store/README.md`.
### Tests

- A child at the top level while its parent is listed, a row under the wrong parent, and a nested row without a parent link are each reported once, at that row.
- A child whose parent is not listed passes at the top level.
- Another project's epic passes in any position.
- The live tracker passes.
### Delivery

`validate_cards` reports a project tree that disagrees with the epic cards, such as nested epics in a flat list, until the reported rows are moved. Until [TASK-TTRACK-0067](TASK-TTRACK-0067.md) ships, every commit runs it; after that, `ttrack.py --check` and commits that change the configuration do. This repository's tracker already agrees.
### Notes

No code migration nests existing lists, because the tools have no release yet.
## Epics
- [EPIC-TTRACK-0009](../all_epics/EPIC-TTRACK-0009.md)
## Depends on
- is blocked by [TASK-TTRACK-0062](TASK-TTRACK-0062.md) Update the project's epic tree when an epic's parent changes
- is blocked by [TASK-TTRACK-0063](TASK-TTRACK-0063.md) Change an epic's parent by moving its row in the project
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
