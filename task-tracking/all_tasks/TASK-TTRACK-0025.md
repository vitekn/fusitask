# Classify changes into logical actions and check grants

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0025 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Classify each commit's card changes into the [§5 actions](../../docs/technical-specification.md#permission-grants) and check them against `CONFIG/permissions.md`. The server in milestone F will reuse the module with the authenticated actor. Until then, the hook checks them only for a contributor who sets `fusitask.account`.

### Implementation

1. Add `fusitask/permissions.py` with `classify_changes(old, working) -> list[Action]`. It works on the indexed root cards of [TASK-TTRACK-0023](TASK-TTRACK-0023.md)'s run, which are the cards the user edited, and returns each `Action(name, scope, entity_id, path)`:
   - a new card is `<kind>.create`, and a changed field, title, or prose is `<kind>.edit`;
   - an epic `## Tasks` or child row change is `epic.membership`, and a sprint `## Tasks` or task `## Sprints` change is `sprint.membership`;
   - a sprint moved into `completed.md` is `sprint.close`, and out of it is `sprint.reopen`;
   - a `CONFIG` change is `config.edit`, `permissions.md` is `permissions.edit`, a project `config.md` is `project.edit`, and other tracker files are `repository.maintain`.

   The scope is `project:<CODE>` from the entity ID, or `repository`. Cards that only the handlers rewrote need no action.
2. Add `denied_actions(grants, account, actions) -> list[Action]`. A repository grant covers every project.
3. In `hooks.pre_commit`, when `git config --local --get fusitask.account` is set, block the commit and list each denied action with its entity and path. Without the setting, skip the check.
4. Describe `fusitask.account` and the local check in the format guide.
### Tests

- Each action above is classified from a fixture edit, with its project or repository scope.
- An epic membership edit needs only `epic.membership`, although the hook also rewrites the task card.
- A repository grant covers a project action. A project grant does not cover another project.
- With `fusitask.account` set, a denied action blocks the commit. Without it, the commit passes.
### Notes

The server-side original-policy ceiling and same-push grants belong to milestone F. Comment actions and the comment author check belong to [TASK-TTRACK-0031](TASK-TTRACK-0031.md).
## Epics
- [EPIC-TTRACK-0006](../all_epics/EPIC-TTRACK-0006.md)
## Depends on
- is blocked by [TASK-TTRACK-0018](TASK-TTRACK-0018.md) Load the tracker configuration in the v2 model and remove the v1 reader
- is blocked by [TASK-TTRACK-0023](TASK-TTRACK-0023.md) Apply card changes from the pre-commit hook and stage the tracker
- blocks [TASK-TTRACK-0031](TASK-TTRACK-0031.md) Classify comment changes in task and epic cards as comment actions
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
