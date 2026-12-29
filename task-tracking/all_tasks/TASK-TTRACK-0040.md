# Notice edits to non-ASCII card names in a workflow change

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0040 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-03 (major) of the code review.

A `taskWorkflow` change must be committed alone. `_get_workflow_migration()` in `card_changes.py` lists the changed files without `-z`, so Git quotes a name such as `José_Silva.md` as `"Jos\303\251_Silva.md"`. Neither checkout has a file of that name, and the edit counts as unchanged. The migration then returns without comparing cards, so the edit is committed and its linked cards are never updated. The same edit to `Ana_Silva.md` is refused.

### Implementation

1. In `_get_workflow_migration()`, add `-z` to the `git diff --name-only` and `git ls-files --others` calls. Decode the output with `os.fsdecode()` and split it at `\0`, as `_changed_card_paths()` does.
### Tests

- A workflow change with an edited `all_users/José_Silva.md` is reported at the `## Settings` block, names that file, and writes no card.
- The same holds for an untracked card with a non-ASCII name.
### Delivery

Every other tracker edit in a workflow commit is refused, whatever the file is called.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- blocks [TASK-TTRACK-0047](TASK-TTRACK-0047.md) Run Git through one module
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
