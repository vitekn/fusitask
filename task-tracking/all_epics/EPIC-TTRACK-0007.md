# Comments in task and epic cards

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | EPIC-TTRACK-0007 |
| FIELD_ASSIGNEE | |

## Description

### Goals

- Discuss an epic's scope and decisions in the epic card itself, the same way task comments work.
- Use one comment format and one set of rules for tasks and epics: comment IDs are unique across the tracker, the author and creation time stay fixed, and people edit or delete only their own comments.
- Let a contributor write only the comment body, and let the hook compose the rest of the record.
- Keep existing epics valid. An epic without `## Comments` still loads, and writing it adds the empty section.
### Comments workflow

The workflow is the same for a task and an epic.

1. A contributor appends a draft to the end of the card's final `## Comments` section: a `### COMMENT` heading and a Markdown body with level-four or deeper headings. On commit, the hook gives the draft a `COMMENT-<UUID>` heading, the contributor's `ttrack.account` in `FIELD_AUTHOR`, and the commit time in `FIELD_CREATED_AT`. A contributor can also write the full record by hand.
2. To change or remove a comment, the contributor edits or deletes their own record and keeps its author and creation time.
3. On `git commit`, the pre-commit hook writes the card with its comment records exactly as written. The validator reports a malformed record or a comment ID already used by any task or epic.
4. When a contributor sets `ttrack.account`, the hook classifies each comment change as `comment.add`, `comment.edit-own`, or `comment.delete-own` in the card's project. It blocks the commit when no grant covers the change, or when the account edits or deletes another author's comment. Server-side authentication of the pusher stays in milestone F.
### Implementation

Each task does one piece of the work for task and epic cards together.

- `EpicCard` declares a final `## Comments` section and parses it with the `CommentSection` that `TaskCard` uses, so both kinds share the record parser and writing.
- The validator's tracker-wide ID check reads the comments of both kinds.
- Comment actions and the author check extend [TASK-TTRACK-0025](../all_tasks/TASK-TTRACK-0025.md)'s permission check, which leaves comments to this epic.
- The task and epic constructors fill draft records from `ObjectStorage.account` and `ObjectStorage.reference_time`.
- The epic template, format guide, workflow guide, specification, and task-tracker skill describe one comment workflow for both kinds.
### Delivery sequence

| Task | Scope | Status |
| --- | --- | --- |
| `TASK-TTRACK-0030` | Read and write comment records in task and epic cards | To do |
| `TASK-TTRACK-0033` | Check comment IDs across task and epic cards | To do |
| `TASK-TTRACK-0034` | Document comments in task and epic cards | To do |
| `TASK-TTRACK-0031` | Classify comment changes in task and epic cards as comment actions and check their author | To do |
| `TASK-TTRACK-0032` | Fill draft comment records in task and epic cards from `ttrack.account` and the commit time | To do |

```mermaid
flowchart LR
    T30["0030 Comment records"] --> T33["0033 Comment ID check"]
    T30 --> T34["0034 Comment docs"]
    T30 --> T31["0031 Comment actions"]
    T25["0025 Logical actions and grants"] --> T31
    T30 --> T32["0032 Draft comments"]
```

0030 can start now. 0033, 0034, and 0032 wait only for 0030 and can proceed in parallel. 0031 also waits for [TASK-TTRACK-0025](../all_tasks/TASK-TTRACK-0025.md).
## Linked epics
- has parent [EPIC-TTRACK-0005](EPIC-TTRACK-0005.md) B Commit tracker changes through the Git hooks
## Tasks
- [TASK-TTRACK-0030](../all_tasks/TASK-TTRACK-0030.md) Read and write comment records in task and epic cards
- [TASK-TTRACK-0031](../all_tasks/TASK-TTRACK-0031.md) Classify comment changes in task and epic cards as comment actions
- [TASK-TTRACK-0032](../all_tasks/TASK-TTRACK-0032.md) Fill draft comment records from fusitask.account and the commit time
- [TASK-TTRACK-0033](../all_tasks/TASK-TTRACK-0033.md) Check comment IDs across task and epic cards
- [TASK-TTRACK-0034](../all_tasks/TASK-TTRACK-0034.md) Document comments in task and epic cards
## Comments
<!-- ### COMMENT -->
### COMMENT-3aeb1ee2-80fb-443b-8721-b1fe1d853b12

_**Victor Nikiforov** / 2026-12-17T12:37:49Z_

 looks like that was the last task in this epic

### COMMENT-2eb8a54d-38a3-47ed-9e45-6b8c504e4101

_**Victor Nikiforov** / 2026-12-17T12:39:32Z_

another comment

### COMMENT-1a991fdf-1bb7-4ce2-9641-66ed56b62ccc

_**Victor Nikiforov** / 2026-12-17T12:39:52Z_

and one more
