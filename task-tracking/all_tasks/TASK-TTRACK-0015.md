# Report custom headings in sprint lists and keep line endings when writing cards

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0015 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Fix two v2 defects found while updating the specification for [TASK-TTRACK-0014](TASK-TTRACK-0014.md).

- **Custom heading in a sprint list.** A project sprint list such as `projects/FOO/sprints/active.md` with a heading after its title, such as `## Notes`, fails to load with `KeyError: 'Description'`. `Document.__init__` moves custom sections into `unknown_section_target`, which defaults to `*.Description`, and the sprint list structure `{"*": "*"}` has no `## Description`. `check_task_tracking.py` catches only `ValueError` and `OSError`, so it stops with a traceback instead of reporting the file. `--compare` reports only `working <path>: 'Description'`.
- **Mixed line endings.** Writing a card whose lines end in CRLF gives its headings and rewritten rows LF endings, while its prose keeps CRLF. `Section.normalize` and `DocumentText.append` emit `\n`. [§4](../../docs/technical-specification.md#4-storage-and-document-grammar) requires keeping a document's LF or CRLF endings.

### Implementation

1. In `extract_unknown_sections` (`model/base/sections_base.py`), keep the heading line of each custom section on its `Section`.
2. In `Document.__init__` (`model/base/document.py`), resolve `unknown_section_target` before moving custom sections. When it names no section, raise `ParseError` at the first custom heading's line with the pattern "no heading after the title".
3. In `Document.__init__`, record the source's line ending: `\r\n` when the first line ends with CRLF, otherwise `\n`. In `Document.write`, open the file with `newline=""` and write `normalized` with every line ending replaced by the recorded one. `_place_card` in `list_entity_ids.py` writes through `Document.write`, so placed drafts keep their endings too.
### Tests

- Loading a sprint list with `## Notes` under its title raises `ParseError` at that heading line. `check_task_tracking.py` prints the error and exits with status 1.
- Writing a CRLF task produces only CRLF line endings, and writing an LF task keeps LF. Compare the written bytes.
- After a status change in a committed CRLF task in a running CRLF sprint, `sync_card_changes` writes both cards with CRLF endings. A second run changes no file.
### Delivery

Cards keep their CRLF or LF endings when `--compare`, `--place-files`, or the no-argument driver writes them. A custom heading in a sprint list is reported at its line by `--compare` and `check_task_tracking.py`.
### Notes

A source with mixed endings is written entirely with the ending of its first line.
## Epics
- [EPIC-TTRACK-0004](../all_epics/EPIC-TTRACK-0004.md)
## Depends on
## Sprints
### Active
- [SPRINT-TTRACK-0002](../all_sprints/SPRINT-TTRACK-0002.md) The first sprint [RUNNING]
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
