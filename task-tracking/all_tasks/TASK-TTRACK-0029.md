# Migrate cards through versioned task workflow changes

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0029 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Version the tracker configuration, keep every workflow migration in it, and have `ttrack.py --compare` and the pre-commit hook migrate the affected cards when the working configuration is newer than `HEAD`'s.

### Configuration contract

`CONFIG/repository.md` `## Settings` gains a required `configVersion` and a `migrations` list that keeps every step:

```json
{
  "formatVersion": 1,
  "defaultBranch": "master",
  "configVersion": 2,
  "taskWorkflow": {"values": ["BACKLOG", "IN_PROGRESS", "DONE"], "default": "BACKLOG"},
  "migrations": [
    {"fromVersion": 1, "toVersion": 2, "taskWorkflow": {"TODO": "BACKLOG", "-": "DONE"}}
  ]
}
```

- `configVersion` is a positive integer. The starter and `task-tracking/` start at `1` with `"migrations": []`.
- Each step goes from one version to the next. The steps run from `1`, or the first kept step, up to `configVersion` without gaps.
- A step's `taskWorkflow` maps only the renamed values, old to new. A value of the earlier version that is neither in the new `values` nor renamed is dropped, and its cards move to the status the `"-"` key names, or to the new workflow's default without it. A new value that no rename targets is added.
### Implementation

1. In `configuration.py`, read `configVersion` and `migrations` into `RepositorySettings.config_version` and `RepositorySettings.migrations`, a tuple of `WorkflowMigration(from_version, to_version, renames)`. Report a non-positive version, a step that does not advance by one, a gap, or a last step that does not end at `configVersion`, at the `## Settings` block. Add both keys to the starter and `task-tracking/` `repository.md`, and describe them in the file prose and the format guide.
2. Add `ttrack_git/migration.py` with `plan_workflow_migration(committed, working) -> dict[str, str] | None`. It composes the steps from the committed `configVersion` to the working one into one map from each committed value to its working value. A dropped value maps to its step's `"-"` target, or to that step's workflow default without one. It returns `None` when the versions are equal.
   - Report a working version below the committed one, a rename source that is not a committed value, and a rename or `"-"` target that is not a working value.
   - A changed `taskWorkflow.values` at an unchanged `configVersion` keeps today's behavior: the checker reports the cards that use a removed value.
3. Add `migrate_workflow(storage, mapping)` to `migration.py`. It loads and writes each card that uses the task workflow:
   - **Tasks:** `FIELD_STATUS` takes its mapped value.
   - **Open and running sprints:** a renamed group keeps its rows under the new heading. A dropped group's rows move to the group of their mapped status: in a running sprint they follow their task's new status, and in a backlog sprint they are appended to that group in their written order. New values appear through the usual group order of [TASK-TTRACK-0019](TASK-TTRACK-0019.md).
   - **Completed sprints:** unchanged.
   - **`projects/<CODE>/config.md`:** rename the `taskStatusOrder` values, delete the dropped ones, and append the new ones in workflow order.
4. In `card_changes.sync_card_changes`, after the working configuration loads and before comparing cards, read the committed configuration from the historical checkout, call `plan_workflow_migration`, and run `migrate_workflow` on the working store when it returns a map. Map the committed task status and sprint group names through the same map in `read_card_pairs`, so a migrated value compares as unchanged and is not checked as a transition.
5. Describe `configVersion` and `migrations` in [§5](../../docs/technical-specification.md#5-configuration-and-permissions).
### Tests

- From version 1 (`TODO`, `IN_PROGRESS`, `DONE`) to version 2 (`BACKLOG`, `DONE`, `REVIEW`, default `BACKLOG`, renaming `TODO` to `BACKLOG`, `"-"` to `DONE`), with `transitions` that do not list `TODO`, one `--compare`:
  - Moves `TODO` tasks to `BACKLOG` and `IN_PROGRESS` tasks to `DONE`, without a transition error.
  - Renames the running sprint's groups and moves its `IN_PROGRESS` rows under `DONE`, with `REVIEW` added.
  - Renames the backlog sprint's `TODO` heading in place, appends its `IN_PROGRESS` rows to `DONE`, and appends `REVIEW`.
  - Leaves the completed sprint unchanged.
  - Rewrites the project's `taskStatusOrder` without `IN_PROGRESS` and with `REVIEW` appended.
  - Leaves the checker clean, and a second `--compare` changes nothing.
- Without `"-"`, the `IN_PROGRESS` tasks move to the default `BACKLOG`.
- Two steps from version 1 to version 3 compose into one map.
- A lower working version, a gap, a rename source missing from the committed values, and a rename target missing from the working values are reported at the `## Settings` block, and no card is written.
- An unchanged `configVersion` writes no migration.
### Delivery

A workflow change commits as one configuration edit: bump `configVersion`, add the step, and commit. The hook, or `ttrack.py --compare`, migrates every affected task, open and running sprint, and project override in the same commit.
### Notes

Migrations run forward only, and only for the task workflow. Custom field migrations belong with [TASK-TTRACK-0020](TASK-TTRACK-0020.md).

- Steps compose without the intermediate versions' values: renames apply in turn, and a status whose result is not a working value is dropped to the `"-"` target of the latest step with one, or to the working default. Only the first step's rename sources are checked against the committed values.
- A group or order entry whose new name already exists appends after it; otherwise it takes the new name in place.
- The deleted-section check skips a committed status group the working card no longer has.
## Epics
- [EPIC-TTRACK-0006](../all_epics/EPIC-TTRACK-0006.md)
## Depends on
- is blocked by [TASK-TTRACK-0019](TASK-TTRACK-0019.md) Order sprint status groups by project and sprint state
- relates to [TASK-TTRACK-0035](TASK-TTRACK-0035.md) Migrate sprint groups when a task status is added
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
