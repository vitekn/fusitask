# Update the rows that show a card's title when the title changes

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0017 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

A link row shows its target's title after the link, such as `- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Enable checkout`. When a card's title changes, the rows other cards hold for it keep the old title. Task rows are rebuilt only when edited. Sprint links and named epic links are rebuilt on every write, but only for cards that the run loads.

Every relationship is stored at both ends, so the links in the renamed card name every card that shows its title:

| Renamed card | Rows to rewrite |
| --- | --- |
| Task | The task's row in each epic of its `## Epics`, the reciprocal row in each task of its `## Depends on`, its row in each sprint of its `## Sprints`, and its row in its assignee's profile `## Tasks` |
| Sprint | The backlink in each member task's `## Sprints`, and its row in the project sprint list |
| Epic | The reciprocal row in each epic of its `## Linked epics` |

### Implementation

1. In `compare_card_items` (`fusitask/card_changes.py`), compare the committed and working titles, `document.body["*"].header`. When they differ, call a new `on_title_changed(old, new, context)` on the observer, which calls `on_title_changed(old, new)` on the working entity. Add the observer method to `CardChangeObserver` and `LoggingCardChangeObserver` in `change_observer.py`, and log the change like the other handlers.
2. In `TaskEntity.on_title_changed`, replace this task's row in each target card from the table with a row rendered from the new title. Use `TaskLink.fromTaskId` for epic and profile rows, `TaskRelationshipLink.fromTaskId` with the inverse role for reciprocal rows, and `InSprintTaskLink.fromTaskId` with the row's own assignee marker for sprint rows. Keep each row's position.
3. In `SprintEntity.on_title_changed` and `EpicEntity.on_title_changed`, load the target cards from the table through the factory. Their links are rebuilt on write, so `sync_card_changes` writes them with the new title.
4. In [§4](../../docs/technical-specification.md#4-storage-and-document-grammar) and the [format guide](../../product/git-store/starter/docs/format.md), state that a title change rewrites the rows that show it in linked cards.
### Tests

- Renaming a task rewrites its row in its epic, in a prerequisite's reciprocal row, in its active sprint with the assignee marker kept, and in its assignee's profile. Other rows keep their text, and a second `--compare` changes no file.
- Renaming a sprint rewrites its member tasks' backlinks and its project sprint list row. Renaming an epic rewrites a linked epic's named row.
- A card with an unchanged title loads no extra cards.
## Epics
- [EPIC-TTRACK-0004](../all_epics/EPIC-TTRACK-0004.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
