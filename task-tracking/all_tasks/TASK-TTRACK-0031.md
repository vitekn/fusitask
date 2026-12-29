# Classify comment changes in task and epic cards as comment actions

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0031 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Add the comment actions and the author check to [TASK-TTRACK-0025](TASK-TTRACK-0025.md)'s permission check, for task and epic comments together.

### Implementation

1. In `permissions.classify_changes`, compare the `comment_section` records of a task or epic card's old and working versions. A new record is `comment.add`, a changed body is `comment.edit-own`, and a removed record is `comment.delete-own`, scoped to the card's project. Leave comment records out of the card's `task.edit` or `epic.edit` comparison.
2. In `denied_actions`, require the account to match the committed `FIELD_AUTHOR` for a comment edit or removal.
### Tests

- Adding a comment to a task or an epic needs only `comment.add`, not `task.edit` or `epic.edit`.
- Editing or deleting another author's comment in a task or an epic is denied even with `task.edit` or `epic.edit` and both own-comment actions.
- With `fusitask.account` set, the hook blocks a commit that edits another author's comment.
### Delivery

With `fusitask.account` set, the hook checks comment changes in task and epic cards against the grants and the comment authors.
## Epics
- [EPIC-TTRACK-0007](../all_epics/EPIC-TTRACK-0007.md)
## Depends on
- is blocked by [TASK-TTRACK-0025](TASK-TTRACK-0025.md) Classify changes into logical actions and check grants
- is blocked by [TASK-TTRACK-0030](TASK-TTRACK-0030.md) Read and write comment records in task and epic cards
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
