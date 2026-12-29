# Parse entity Markdown and retain source ranges

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0003 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description
### Implementation

1. Set up the importable `product/git-store/ttrack_git` Python package and record its Markdown parser dependency. Use CommonMark block structure and retain offsets into the original decoded source.
2. Implement `documents.read_markdown(path, text)` for source ranges and block recognition, and `documents.parse_document(path, text)` for the entity title, `## Fields`, structured links, and scoped comment records. Return parsed data and path/line diagnostics.
3. Read reserved headings and list items from their top-level Markdown context. Preserve each parsed field value and link destination range for focused edits.
### Tests

- Read all four entity kinds. Check that a fenced example cannot create fields or relationships and that duplicate reserved sections and multiline field values yield diagnostics at the source.
### Delivery

Python callers can use the document parser to read individual entity files and locate source spans.
## Epics
- [EPIC-TTRACK-0002](../all_epics/EPIC-TTRACK-0002.md)
## Depends on
- is blocked by [TASK-TTRACK-0001](TASK-TTRACK-0001.md) Specify the v1 file format for implementers
- blocks [TASK-TTRACK-0004](TASK-TTRACK-0004.md) Read and check tracking configuration
- blocks [TASK-TTRACK-0005](TASK-TTRACK-0005.md) Apply focused edits without rewriting Markdown
- blocks [TASK-TTRACK-0006](TASK-TTRACK-0006.md) Index canonical entities and relationships in a checkout
- blocks [TASK-TTRACK-0008](TASK-TTRACK-0008.md) Resolve prerequisites written as task titles
## Sprints

### Active
### Completed
- [SPRINT-TTRACK-0001](../all_sprints/SPRINT-TTRACK-0001.md) Foundation sprint [CLOSED]
### Backlog
## Comments
<!-- ### COMMENT -->
