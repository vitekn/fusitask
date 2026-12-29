# Share the code of parallel fields, lists, and reciprocal links

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0054 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-06 (major) of the code review.

Families of classes repeat the same code and have started to differ. Six list sections parse, clear, and append rows in the same way. Five ID fields and nine field-name checks repeat one pattern. The task, sprint, and epic constructors each read the ID row, and only epics lack the placeholder rule. `_sync_linked_tasks()` and `_sync_linked_epics()` repeat about 45 lines.

### Implementation

Each step can be committed on its own.

1. In `fields.py`, add `TypedField(Field)`, which checks the row's name against `type(self).model_name`, and derive the typed fields from it. Give `IdField` an `id_type`, one stored ID, and one `fromId()`. `UserIdField` still writes the filename stem.
2. Add `TypedField.fromValue(value)`, and use it for the eleven schedule rows that `SprintEntity` builds inline.
3. Replace the six list sections with one `LinkListSection`, generic in its link class, with `parsed_links`, `clear()`, and `append()`. Pass the function that parses a row, so a bare row under `## Depends on` still means `is blocked by`.
4. Add one function beside `restore_committed_id()` that returns the ID row from the card or the filename, or reports the missing row with an example. Use it in the three constructors, which gives epics the placeholder rule.
5. Add a package `ttrack_git/sync/` for updates that one card's change makes to other cards, and list it in `pyproject.toml`. It imports the entities, and they do not import it. Give `sync/dispatch.py` a table of link handlers by entity class and section path. `LoggingCardChangeObserver.on_links_changed()` looks there first, then passes the change to the entity. Log each change once, as now.
6. Move these updates from the entity classes to functions in `sync/links.py`, and register them in the table:

| Current method | Change |
| --- | --- |
| `TaskEntity._sync_epics()`, `EpicEntity._sync_tasks()` | Move |
| `TaskEntity._sync_linked_tasks()`, `EpicEntity._sync_linked_epics()` | Share one function that takes the inverse role and the function that builds the backlink. Each caller keeps its own rules: a task can link to itself only as a prerequisite, and an epic's new parent is checked |
| `_parent_ids()`, `_check_new_parent()` | Move |

The entities keep the methods that edit only their own card, such as `add_epic()` and `remove_task()`.
### Tests

- The existing suite passes with only names changed, and calls redirected to the moved functions.
- An epic whose filename gives its ID and whose row holds `EPIC-FOO-0000` loads under the ID of its filename.
### Delivery

Behavior stays the same, apart from the epic placeholder rule. A new field or list section needs a few lines. Task and epic links are updated outside the entity classes. Sprint, assignee, status, and title updates stay in them until [TASK-TTRACK-0058](TASK-TTRACK-0058.md).
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- is blocked by [TASK-TTRACK-0050](TASK-TTRACK-0050.md) Type-check the links between entities
- is blocked by [TASK-TTRACK-0053](TASK-TTRACK-0053.md) Define project codes and placeholder numbers once
- blocks [TASK-TTRACK-0057](TASK-TTRACK-0057.md) Give names shared between modules public names
- blocks [TASK-TTRACK-0058](TASK-TTRACK-0058.md) Move cross-card updates out of the entities and rename their classes
- blocks [TASK-TTRACK-0059](TASK-TTRACK-0059.md) Use snake_case for method names
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
