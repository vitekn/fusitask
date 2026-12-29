# A.1 Validate and normalize draft Markdown

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | EPIC-TTRACK-0004 |
| FIELD_ASSIGNEE | |

## Description

Normalize [draft dates, derivable fields, and entity references](../../docs/technical-specification.md#draft-input-validation-and-normalization) in the uncommitted working tree. The v2 card model does this when the development driver writes cards. Milestone B runs the same code from the pre-commit hook.

### How draft input is normalized

```mermaid
flowchart TD
    draft["Draft card in the working tree"] --> parse["Typed field and link classes parse each row"]
    parse -->|"Row missing"| derive["The entity constructor derives the value"]
    parse --> compare["--compare compares the card with HEAD"]
    derive --> compare
    compare --> handlers["Entity handlers update the related cards"]
    handlers --> write["The card and the cards the handlers loaded are written in canonical form"]
```

- Each field and link class parses its own row and accepts the shorthand its rules allow. For example, the `## Depends on` row `- TASK-FOO-0002` is written as `- is blocked by [TASK-FOO-0002](TASK-FOO-0002.md) Validate the address`.
- An entity constructor fills derivable rows, such as an ID from the path and a task's default status and empty assignee.
- `list_entity_ids.py --compare` compares each changed card with `HEAD` and runs the entity handlers, then writes every loaded card in canonical form. `--place-files` assigns IDs and filenames to drafts.
### Delivery sequence

| Task | Scope | Status |
| --- | --- | --- |
| `TASK-TTRACK-0012` | Compare two versions of a card and pass field and link changes to the entity handlers | Done |
| `TASK-TTRACK-0013` | Keep entity IDs tracker-relative and resolve checkout paths through the factory | Done |
| `TASK-TTRACK-0014` | Reconcile the v2 model and development driver with the specification | Done |
| `TASK-TTRACK-0015` | Report custom headings in sprint lists and keep line endings | Done |
| `TASK-TTRACK-0016` | Write a sprint row that a status change moves in canonical form | Done |
| `TASK-TTRACK-0008` | Resolve prerequisites written as task titles | Dropped: references use IDs only |
| `TASK-TTRACK-0009` | Normalize draft dates and periods in sprint schedules | Done |
| `TASK-TTRACK-0010` | Fill empty derivable values and check IDs against filenames | To do |
| `TASK-TTRACK-0011` | Report links whose label and destination name different cards | Dropped: writes derive the path from the ID, and the validator checks committed paths |
| `TASK-TTRACK-0017` | Update the rows that show a card's title when the title changes | To do |
| Milestone B | Run the comparison and handlers from the pre-commit hook | Planned |
## Linked epics
## Tasks
- [TASK-TTRACK-0008](../all_tasks/TASK-TTRACK-0008.md) Resolve prerequisites written as task titles
- [TASK-TTRACK-0009](../all_tasks/TASK-TTRACK-0009.md) Normalize draft dates and periods
- [TASK-TTRACK-0010](../all_tasks/TASK-TTRACK-0010.md) Fill derivable fields in draft documents
- [TASK-TTRACK-0011](../all_tasks/TASK-TTRACK-0011.md) Report links whose label and destination name different cards
- [TASK-TTRACK-0012](../all_tasks/TASK-TTRACK-0012.md) Report field and link changes from two versions of a card
- [TASK-TTRACK-0013](../all_tasks/TASK-TTRACK-0013.md) Keep entity IDs relative and resolve paths in the factory
- [TASK-TTRACK-0014](../all_tasks/TASK-TTRACK-0014.md) Reconcile the v2 model and development driver with the specification
- [TASK-TTRACK-0015](../all_tasks/TASK-TTRACK-0015.md) Report custom headings in sprint lists and keep line endings when writing cards
- [TASK-TTRACK-0016](../all_tasks/TASK-TTRACK-0016.md) Write a sprint row that a status change moves in canonical form
- [TASK-TTRACK-0017](../all_tasks/TASK-TTRACK-0017.md) Update the rows that show a card's title when the title changes
## Comments
<!-- ### COMMENT -->
