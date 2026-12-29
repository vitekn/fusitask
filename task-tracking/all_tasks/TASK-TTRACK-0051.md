# Find headings and code fences with one scanner

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0051 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-18 (minor) of the code review.

`_heading_lines()` in `sections_base.py` and `find_json_block()` in `configuration.py` each implement the rules for opening and closing a code fence. A comment asks readers to keep them in step.

### Implementation

1. Add `model/headings.py` with the heading and fence patterns and two functions. `fenced_blocks(text)` returns the opening index, closing index, and info string of each code block, and an unclosed block runs to the end. `heading_lines(text, structure)` skips the lines inside those blocks.
2. Use `heading_lines()` in `sections_base.py`, `comment_section.py`, and `configuration.py`.
3. In `find_json_block()`, replace the fence loop with a filter over `fenced_blocks()` for `json` blocks inside the section.
### Tests

- The existing section and configuration tests pass unchanged, including unclosed fences, longer closing fences, and backticks in an info string.
### Delivery

Cards and configuration files follow the same fence rules.
### Notes

`code_migration/migration0_1.py` keeps its own copy. Released migration steps are not edited.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- blocks [TASK-TTRACK-0052](TASK-TTRACK-0052.md) Detect import cycles that pass through package files
- blocks [TASK-TTRACK-0057](TASK-TTRACK-0057.md) Give names shared between modules public names
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
