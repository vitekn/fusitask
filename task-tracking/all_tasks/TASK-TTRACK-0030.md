# Read and write comment records in task and epic cards

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0030 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Give epic cards the final `## Comments` section that task cards have, parsed by the same `CommentSection`.

### Implementation

1. In `model/documents/epic_card.py`, add `"Comments": TEXT_WITH_HEADINGS` after `"Tasks"` in `EpicCard.section_structure`. Add `comment_section: CommentSection`, parsed from the `Comments` section in `__init__`, as `TaskCard` does.
2. In `model/sections/comment_section.py`, change the duplicate-ID error to `a comment ID not already used in this card`, and change the docstrings from task comments to task or epic comments.
3. Add `## Comments` after `## Tasks` in `product/git-store/starter/templates/epic.md`. `task-tracking/templates` links to it.
### Tests

- An epic with two comment records loads their IDs, authors, and creation times. Writing it keeps the records byte for byte, with `## Comments` last.
- Writing an epic that has no `## Comments` adds an empty `## Comments` after `## Tasks` and changes nothing else.
- An epic comment record without `FIELD_AUTHOR` is a `ParseError` at its heading.
- A repeated comment ID in one task or one epic reports `a comment ID not already used in this card`. Update the expectation in `tests/test_card_changes.py`.
### Delivery

Task and epic cards hold comment records with the same parser and writing rules. The hook writes an empty `## Comments` into each epic it rewrites and keeps existing records as written.
### Notes

An existing epic with a heading named `Comments` at any level would now parse as comments. No epic in `task-tracking/` has one.
## Epics
- [EPIC-TTRACK-0007](../all_epics/EPIC-TTRACK-0007.md)
## Depends on
- blocks [TASK-TTRACK-0031](TASK-TTRACK-0031.md) Classify comment changes in task and epic cards as comment actions
- blocks [TASK-TTRACK-0032](TASK-TTRACK-0032.md) Fill draft comment records from fusitask.account and the commit time
- blocks [TASK-TTRACK-0033](TASK-TTRACK-0033.md) Check comment IDs across task and epic cards
- blocks [TASK-TTRACK-0034](TASK-TTRACK-0034.md) Document comments in task and epic cards
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
