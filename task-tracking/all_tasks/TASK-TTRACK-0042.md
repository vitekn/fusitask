# Name the file and source line in errors about rewritten comments

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0042 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-08 (minor) of the code review.

`Section.write_text()` replaces a section with text that has no path and new line numbers. After comments are reordered or a draft is filled, later errors point at `file: .` and at a line of the rewritten section. A reused comment ID in such a card gives no usable location.

### Implementation

1. In `Section.write_text()`, pass the path and filename of the current text to `DocumentText.fromText()`.
2. In `CommentSection._parse()`, build the reordered text from the record lines with their source line numbers instead of joining strings.
3. In `CommentSection.fill_drafts()`, keep the source number of each existing line and give the added heading and author lines the number of the draft heading.
### Tests

- A comment ID reused in a card whose comments were out of order is reported with that card's path and the line of the written heading.
- With `ttrack.account` set to a value the author line cannot hold, such as `a*b`, the error names the card and the draft heading's line.
- Reordering and filling drafts still write the same text as before.
### Delivery

Every comment error leads to a line in the file the user edited.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
