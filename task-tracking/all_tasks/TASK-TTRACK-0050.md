# Type-check the links between entities

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0050 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-05 (major) of the code review.

`get_object()` and `get_target()` return the base class, but their callers use members of one concrete entity. mypy reports 92 errors, so it cannot show a real mistake in the code where entities update each other.

### Implementation

1. Add `model/entities/lookup.py` with three functions. Overloads name the entity class for each ID or link type, and the module imports the entity classes under `TYPE_CHECKING` only:

| Function | Returns |
| --- | --- |
| `get_entity(factory, id)` | The entity of a typed ID |
| `get_target(link)` | The entity a link names, or a `ParseError` at the row when its card is missing |
| `get_removed_target(factory, link)` | The working entity a removed row named, or None when its card is missing |

2. Use them wherever a caller needs the concrete entity, and delete `load_link_target()`. IDs, links, and the factory keep returning the base class and import no entity.
3. Add `sprint_state(id)` and `task_assignee(id)` to `EntityFactory` and `ObjectStorage`, for the two link classes that show those values in their rows.
4. Give `Document` a `title` property that returns `body["*"].header`. Replace the direct reads and `TaskCard.title`.
5. Add a `FieldCard(Document)` base class with `field_section` and `get_fields()` for the five cards that have fields, and delete their copies.
6. Fix the remaining errors by narrowing values. Use neither `Any` nor `# type: ignore` to hide one.
7. Add `[tool.mypy]` to `product/git-store/pyproject.toml`, and the command to "Set up and test" in `CONTRIBUTING.md`.
### Tests

- mypy reports no errors with the committed configuration.
- Renaming `TaskEntity.change_status()` without its callers makes mypy fail in `sprint_entity.py`. Check this once by hand.
- No `ttrack_git` modules import each other in a cycle at run time.
### Delivery

Behavior stays the same. The type check finds a missed caller when entity code is renamed or moved.
### Notes

The entity modules and `lookup.py` still name each other for the type checker. [TASK-TTRACK-0058](TASK-TTRACK-0058.md) removes that cycle.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- is blocked by [TASK-TTRACK-0049](TASK-TTRACK-0049.md) Remove unused code and fix the invalid annotation
- blocks [TASK-TTRACK-0054](TASK-TTRACK-0054.md) Share the code of parallel fields, lists, and reciprocal links
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
