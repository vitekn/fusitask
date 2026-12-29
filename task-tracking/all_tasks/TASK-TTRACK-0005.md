# Apply focused edits without rewriting Markdown

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0005 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description
### Implementation

1. Implement `documents.apply_text_patches(text, patches)` over original-source offsets. Validate that spans are in bounds and do not overlap, then apply replacements from the end of the source.
2. Use the field value ranges from `parse_document` to exercise a status edit and reparse the result. Keep filesystem writes in the caller.
### Tests

- Change a single status in UTF-8 text containing CRLF and non-ASCII prose. Verify that the rest of the source remains byte-for-byte identical and that overlapping patches fail before changing the text.
### Delivery

Callers can use `apply_text_patches` to assemble minimal Markdown edits.
## Epics
- [EPIC-TTRACK-0002](../all_epics/EPIC-TTRACK-0002.md)
## Depends on
- is blocked by [TASK-TTRACK-0003](TASK-TTRACK-0003.md) Parse entity Markdown and retain source ranges
- blocks [TASK-TTRACK-0007](TASK-TTRACK-0007.md) Exercise the Python core on our development tracker
- blocks [TASK-TTRACK-0008](TASK-TTRACK-0008.md) Resolve prerequisites written as task titles
## Sprints

### Active
### Completed
- [SPRINT-TTRACK-0001](../all_sprints/SPRINT-TTRACK-0001.md) Foundation sprint [CLOSED]
### Backlog
## Comments
<!-- ### COMMENT -->
