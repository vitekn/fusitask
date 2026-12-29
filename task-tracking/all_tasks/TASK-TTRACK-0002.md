# Package the starter and entity templates

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0002 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description
### Implementation

1. Create the empty `product/git-store/starter/` layout from §3, including the five configuration files, empty archive catalogs, and directory markers.
2. Ship project, epic, task, and sprint templates in `product/git-store/starter/templates/`. Include the required field placeholders, seeded task and sprint states, and empty relationship sections in canonical order. Copy a filled epic template directly to `all_epics/<epic-id>.md`.
3. Write `product/git-store/starter/README.md` with the standalone and embedded copy steps, the submodule layout, canonical destinations for each template, and a small example that creates a project, task, and sprint membership in both documents. The installer instructions ship in milestone B.
### Tests

- Copy the starter into a temporary directory and follow the quick start. Verify the four filled templates land at the documented paths and the Markdown links open their targets.
### Delivery

A new tracker can start with the [starter checkout](../../product/git-store/starter/README.md), its templates, and a Markdown editor. Automatic checks start in milestone B.
## Epics
- [EPIC-TTRACK-0001](../all_epics/EPIC-TTRACK-0001.md)
## Depends on
- is blocked by [TASK-TTRACK-0001](TASK-TTRACK-0001.md) Specify the v1 file format for implementers
- blocks [TASK-TTRACK-0007](TASK-TTRACK-0007.md) Exercise the Python core on our development tracker
## Sprints

### Active
### Completed
- [SPRINT-TTRACK-0001](../all_sprints/SPRINT-TTRACK-0001.md) Foundation sprint [CLOSED]
### Backlog
## Comments
<!-- ### COMMENT -->
