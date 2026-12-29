# Move cross-card updates out of the entities and rename their classes

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0058 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-20 (minor) of the code review.

`EntityType` is the base class of entities, not a type tag. `LoggingCardChangeObserver` does not log: it forwards each change to its entity. `EntityFactory` also caches entities and supplies the configuration.

The entity classes also call each other's methods, so their modules import each other for the type checker. [TASK-TTRACK-0054](TASK-TTRACK-0054.md) moved the task and epic links to `ttrack_git/sync/`. This task moves the rest, so each entity edits only its own card.

### Implementation

Steps 1 and 2 ship together. Each later step can be committed on its own. Keep the order of updates and checks, because it decides the written rows and the reported error.

1. Move the remaining updates of other cards to functions in `ttrack_git/sync/`:

| Module | From |
| --- | --- |
| `sync/assignee.py` | `model/entities/assignee.py`, and the assignee handlers of `TaskEntity` and `EpicEntity` |
| `sync/sprints.py` | `TaskEntity.change_status()`, `_sync_sprint_backlinks()`, and `leave_backlog_sprints()`; `SprintEntity._sync_group()`; the task updates in `SprintEntity.change_state()`; `SprintListEntity._add_sprints()` |
| `sync/cards.py` | `add_to_project()`, and the updates of other cards in each `on_card_added()` and `on_title_changed()` |

2. Register them in `sync/dispatch.py` by entity class, for field, link, title, and new-card changes. The entities keep `field_handlers` only for rows of their own card, such as `FIELD_ID`, and lose `link_handlers`.
3. Let the methods that stay on an entity take IDs and values instead of other entities: `SprintEntity.move_task_to_status()` takes a `TaskId`, and `change_task_assignee()` a `TaskId` and an `AssigneeField`.
4. Move `SprintEntity.check_task_rows()` to `validate.py`, its only caller.
5. In `model/entities/lookup.py`, replace the `TYPE_CHECKING` block with ordinary imports. In `tests/test_imports.py`, count type-only imports too.
6. Rename the classes in the code, tests, and `architecture.md`:

| Current | New |
| --- | --- |
| `EntityType` | `Entity` |
| `EntityFactory` | `EntityStore` |
| `LoggingCardChangeObserver` | `EntityChangeDispatcher` |

7. Rename the `factory` parameters and attributes that hold the store to `store`.
8. Describe `ttrack_git/sync/` in `architecture.md` and in section 2 of `technical-specification.md`, where they place change handlers in the entity classes.
### Tests

- The suite passes with only names changed, and calls redirected to the moved functions. The type check passes.
- The import test finds no cycle, with type-only imports included.
### Delivery

Behavior stays the same. No entity module imports another, and the rules that change several cards are in one package.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- is blocked by [TASK-TTRACK-0054](TASK-TTRACK-0054.md) Share the code of parallel fields, lists, and reciprocal links
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
