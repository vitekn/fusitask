# Choose entity classes from one registry

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0055 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-19 (minor) of the code review.

`ObjectStorage.get_object()` maps ID types to entity classes in a `match` statement, and `drafts.py` repeats part of the mapping in `_ENTITY_TYPE_BY_ID`. `entity_ids.py` and `ttrack.py` keep further lists.

### Implementation

1. In `model/entities/__init__.py`, add `ENTITY_TYPE_BY_ID` with an entry for each ID class, which can be called with an ID and a factory. Register `SprintListEntity.fromId` for `SprintListId`. Use the registry in `drafts.py` instead of `_ENTITY_TYPE_BY_ID`.
2. In `ObjectStorage.get_object()`, look the entry up by `type(id)` and delete the `match` statement. Keep the `TypeError` for other ID types.
3. In `entity_ids.py`, build the directory map from one tuple of ID classes.
4. In the default mode of `ttrack.py`, use `CARD_GLOBS`. This also writes the project sprint lists. Update the command's docstring and `architecture.md`.
### Tests

- `ObjectStorage` loads each entity kind through the registry and refuses a `FileId`.
- `ttrack.py` without options writes a sprint list's current sprint titles.
### Delivery

Adding an entity kind means adding its classes and registry entry, and its folder to `CARD_GLOBS` and `DATA_DIRECTORIES`.
### Notes

`drafts.py` keeps its own card map. It reads drafts whose ID the entity constructors refuse.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
