# Remove unused code and fix the invalid annotation

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0049 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-24 (minor) of the code review.

Some code has no caller, or only tests call it. The return annotation of `SprintEntity._find_task_link()` raises `TypeError` when evaluated and is a syntax error for mypy.

### Implementation

1. Delete `Date` in `base_types.py` and `ProjectLink` with `links/project_link.py`.
2. Delete `EntityLink.fromUnknownText()` and `create_id_from_text()`, which only it calls, with their tests.
3. Delete `discover_card_changes()` and let its tests call `_changed_card_paths()`. Delete `ProjectShortNameField.getShortName()` and read `project_short_name`. Delete `SprintListSection.normalized_sprints`.
4. Delete the commented-out code in `sections_base.py`.
5. Write the annotation as `tuple[list[InSprintTaskLink], InSprintTaskLink] | None`.
### Tests

- The suite passes with the tests of deleted functions removed and the discovery tests kept.
### Delivery

Behavior stays the same, with less code to type-check and rename in the later tasks.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- blocks [TASK-TTRACK-0050](TASK-TTRACK-0050.md) Type-check the links between entities
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
