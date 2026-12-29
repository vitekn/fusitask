# Require the task workflow in the tracker configuration

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0028 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Make the required `taskWorkflow` in `CONFIG/repository.md` the only source of task statuses, as [§5](../../docs/technical-specification.md#5-configuration-and-permissions) describes. The starter ships the default workflow there, as the example of configuring it. The code keeps no built-in workflow and no legacy `FIELD_STATUS` definition in `CONFIG/task-fields.md`. No tracker exists outside this repository, so nothing needs migrating.

### Implementation

1. Add `taskWorkflow` to `CONFIG/repository.md` in `product/git-store/starter/` and in `task-tracking/`: the values `TODO`, `IN_PROGRESS`, and `DONE`, the default `TODO`, and no `transitions`. Explain each key in the file's prose, with a `transitions` example.
2. In `configuration.py`:
   - Require `taskWorkflow` in `_read_settings` and read it as a required enum. Take the type and requiredness from constants instead of `BUILT_IN_WORKFLOW`.
   - Make `RepositorySettings.task_workflow` a `FieldDefinition`, and have `Configuration.task_workflow` return it.
   - In `_read_schema`, set the task `FIELD_STATUS` from it, add `FIELD_STATUS` to `_RESERVED_FIELDS`, and delete the legacy branch.
3. Delete `BUILT_IN_WORKFLOW` from `model/field_definition.py`. Make `task_workflow(factory)` in `model/workflow.py` return `factory.configuration.task_workflow`. Task and sprint entities then take the values, creation default, and transitions from the configuration.
4. In `create_project.py`, write the backlog sprint's `### <status>` headings from the configured workflow values.
5. Describe `taskWorkflow` as required in the format guide and delete its legacy migration paragraph. Replace the mentions of the built-in workflow in the starter `README.md`, `product/git-store/README.md`, and `architecture.md`.
### Tests

- A `repository.md` without `taskWorkflow` is reported at its `## Settings` block. A `FIELD_STATUS` definition in `task-fields.md` is reported as reserved.
- With the workflow `BACKLOG`, `DOING`, `DONE`, the default `BACKLOG`, and the transitions `BACKLOG` to `DOING` and `DOING` to `DONE`:
  - A task without a status reads `BACKLOG`, and a `TODO` status is reported at its row.
  - `BACKLOG` to `DONE` is reported from a task edit and from a sprint row move, naming both values.
  - `create_project.py` writes the sprint groups `BACKLOG`, `DOING`, and `DONE`.
- Tests and fixtures that used `BUILT_IN_WORKFLOW`, or wrote `repository.md` without `taskWorkflow`, read the starter configuration.
- A second `--compare` leaves the live tracker unchanged.
### Delivery

Every tracker declares its task workflow, and the shipped starter declares `TODO`, `IN_PROGRESS`, and `DONE`. Task statuses, their creation default, their transitions, and the active sprint groups follow the configuration. Project group order overrides arrive with [TASK-TTRACK-0019](TASK-TTRACK-0019.md).
## Epics
- [EPIC-TTRACK-0006](../all_epics/EPIC-TTRACK-0006.md)
## Depends on
- is blocked by [TASK-TTRACK-0027](TASK-TTRACK-0027.md) Reorganize field rules, sprint groups, and card checks for configured values
- blocks [TASK-TTRACK-0019](TASK-TTRACK-0019.md) Order sprint status groups by project and sprint state
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
