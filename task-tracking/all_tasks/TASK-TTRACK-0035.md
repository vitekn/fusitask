# Migrate sprint groups when a task status is added

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0035 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Adding a value to `taskWorkflow.values` in `CONFIG/repository.md` without raising `configVersion` commits silently and leaves every open and running sprint without the new `### <status>` group, against [§5](../../docs/technical-specification.md#5-configuration-and-permissions) and the format guide's rule of one group per status. `_get_workflow_migration` in `card_changes.py` returns None when `configVersion` is unchanged, so no migration runs. Raising `configVersion` with an empty step does not help either: `migrate_workflow` in `migration.py` skips each sprint that has no renamed group.

A migrated running sprint also fails to write when one of its tasks changes status in the same commit: `SprintEntity.check()`, run by every `write()`, checks each row against its task's working status before the task root moves the row. Editing a running sprint card and moving one of its tasks in one commit fails the same way without a migration.

### Implementation

1. In `plan_workflow_migration`, when `configVersion` is unchanged and the working `taskWorkflow.values` differ from the committed ones, return the identity mapping of the committed values if the working values contain all of them. Otherwise raise `ValueError` asking to raise `configVersion` and add a `migrations` step. `_get_workflow_migration` reports it at the `## Settings` block.
2. In `migrate_workflow`, rewrite an open or running sprint when a group is renamed or a working value has no group, instead of only on a rename. `sprint.groups` already appends the missing values: in the project order for a running sprint, after the written groups for a backlog sprint. Completed sprints stay as written. Keep `_migrate_order`, which already appends missing values to each project's `taskStatusOrder`.
3. Require a workflow change to be committed alone. In `_get_workflow_migration`, migrate `HEAD`'s cards in the historical checkout under the working `CONFIG`, then report at the `## Settings` block each changed or untracked tracker file outside `CONFIG` that differs from that result. A second run after the migration changes nothing.
4. In `sync_card_changes`, return after a migration without comparing cards. Delete `_map_committed_card`.
5. Move the running-sprint row check out of `SprintEntity.check()` into `SprintEntity.check_task_rows()`, and call it from `validate_cards` for sprints. `write()` keeps the schedule and group-name checks; the hook's `validate_cards` run still checks the final rows.
6. In the format guide (starter and `task-tracking/` `docs/format.md`), the `CONFIG/repository.md` prose, and §5 of `technical-specification.md`, state that adding a status needs no `configVersion` change, that renaming or dropping one does, and that a workflow change is committed alone.
### Tests

- Adding `REVIEW` between `IN_PROGRESS` and `DONE` with `configVersion` unchanged gives a running sprint the groups `TODO`, `IN_PROGRESS`, `REVIEW`, `DONE`, gives a backlog sprint `REVIEW` after its written groups, leaves a closed sprint unchanged, and appends `REVIEW` to a project `taskStatusOrder`.
- Raising `configVersion` with the step `{"fromVersion": 1, "toVersion": 2, "taskWorkflow": {}}` and the added value gives the same result.
- Dropping or renaming a value with `configVersion` unchanged is reported at the `## Settings` block and writes no card.
- A workflow change with a changed task, a new card, or an edit inside a sprint the migration rewrites is reported at the `## Settings` block, listing those files, and writes no card.
- A raised-version migration run twice before committing changes nothing on the second run.
- Editing a running sprint's description and moving one of its tasks to another status in one commit moves the row and passes `validate_cards`.
- `validate_cards` still reports a running sprint row outside its task's status group.
### Delivery

Adding a task status in its own commit gives every open and running sprint and every project order the new group. Removing or renaming a status still requires a versioned migration step. A workflow change committed with other tracker edits is refused. Running sprint edits and task status changes apply together in one commit.
## Epics
- [EPIC-TTRACK-0006](../all_epics/EPIC-TTRACK-0006.md)
## Depends on
- relates to [TASK-TTRACK-0029](TASK-TTRACK-0029.md) Migrate cards through versioned task workflow changes
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
