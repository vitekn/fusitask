# Give names shared between modules public names

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0057 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-17 (minor) of the code review.

Modules import 14 underscore names from each other, so the underscore no longer shows what is safe to change. The review counted 17. [TASK-TTRACK-0051](TASK-TTRACK-0051.md) gave the two scanner names a public home, and [TASK-TTRACK-0049](TASK-TTRACK-0049.md) deleted the link class that imported `_PROJECT_ID_PATTERN`.

### Implementation

1. Remove the underscore from these names and update the modules that import them, including `change_observer.py` and `sync/links.py`:

| Module | Names |
| --- | --- |
| `model/base/links_base.py` | `_relative_link_path`, `_render_link` |
| `model/base/entities_base.py` | `_link_source_rows` |
| `model/base_types.py` | `_DATE_PATTERN`, `_DATETIME_PATTERN`, `_DURATION_PATTERN` |
| `model/entity_ids.py` | `_TASK_ID_PATTERN`, `_EPIC_ID_PATTERN`, `_SPRINT_ID_PATTERN` |
| `model/links/epic_relationship_link.py` | `_PARENT_ROLE` |
| `model/links/task_relationship.py` | `_BARE_LINK_PREFIX` |
| `model/documents/sprint_list.py` | `_SprintList` |
| `model/entities/assignee.py` | `_assignee_profile`, `_sync_entity_link_in_user_card` |

2. Rename `Field._parse_value()`, which `CustomFields` calls, to `parse_value()`.
### Tests

- The suite and the type check pass. No module in `ttrack_git` imports an underscore name from another module.
### Delivery

Behavior stays the same. In the package, an underscore again means that a name is used in one module only.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- is blocked by [TASK-TTRACK-0051](TASK-TTRACK-0051.md) Find headings and code fences with one scanner
- is blocked by [TASK-TTRACK-0054](TASK-TTRACK-0054.md) Share the code of parallel fields, lists, and reciprocal links
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
