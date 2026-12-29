# Specify the v1 file format for implementers

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0001 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description
### Implementation

1. Write `product/git-store/starter/docs/format.md` as the shared reference for §11.A. Define canonical paths and IDs, `## Fields` and braced single-line values, reserved sections, inline relationship links, comment records, and the `CONFIG` JSON blocks.
2. Give one complete example per entity kind and settle parser boundaries for empty blocks, prose after fields, escaped link labels, and case-sensitive path matching. Define paths relative to the tracking root and describe how a Git host maps them to tree paths for standalone, submodule, and embedded layouts.
### Delivery

Contributors can author files from the [v1 format guide](../../product/git-store/starter/docs/format.md). Starter files and code can implement the same examples.
## Epics
- [EPIC-TTRACK-0001](../all_epics/EPIC-TTRACK-0001.md)
## Depends on
- blocks [TASK-TTRACK-0002](TASK-TTRACK-0002.md) Package the starter and entity templates
- blocks [TASK-TTRACK-0003](TASK-TTRACK-0003.md) Parse entity Markdown and retain source ranges
## Sprints

### Active
### Completed
- [SPRINT-TTRACK-0001](../all_sprints/SPRINT-TTRACK-0001.md) Foundation sprint [CLOSED]
### Backlog
## Comments
<!-- ### COMMENT -->
