# B.1 Read the tracker configuration

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | EPIC-TTRACK-0006 |
| FIELD_ASSIGNEE | |

## Description

Deliver [milestone B.1](../../docs/technical-specification.md#11-incremental-implementation-and-integration): the card model reads the [configuration](../../docs/technical-specification.md#5-configuration-and-permissions) and applies the configured task workflow, sprint status groups, and custom fields, and a contributor can check a commit against the grants. The rules run inside `sync_card_changes` and `validate_cards`, so they apply through `--compare` and, once [B](EPIC-TTRACK-0005.md) ships, through the pre-commit hook without changes to the hook.

### How configuration reaches the cards

```mermaid
flowchart TD
    files["CONFIG files and projects/CODE/config.md"] --> storage["ObjectStorage loads them once per tracking root"]
    storage --> working["The working store applies the working configuration"]
    storage --> old["The historical store reads the committed configuration"]
    working --> rules["Status values, transitions, sprint groups, and custom field checks in the entities"]
    working --> grants["The hook checks the commit's actions against the grants when ttrack.account is set"]
```
### Delivery sequence

| Task | Scope | Status |
| --- | --- | --- |
| `TASK-TTRACK-0018` | Load the tracker configuration in the v2 model and remove the v1 reader | Done |
| `TASK-TTRACK-0027` | Reorganize field rules, sprint groups, and card checks for configured values | Done |
| `TASK-TTRACK-0028` | Require the task workflow in the tracker configuration | Done |
| `TASK-TTRACK-0019` | Order sprint status groups by project and sprint state | Done |
| `TASK-TTRACK-0029` | Migrate cards through versioned task workflow changes | Done |
| `TASK-TTRACK-0020` | Check custom fields and write their creation defaults | Done |
| `TASK-TTRACK-0025` | Classify changes into logical actions and check grants | To do |

```mermaid
flowchart LR
    T18["0018 Configuration"] --> T27["0027 Field rules and sprint groups"]
    T27 --> T28["0028 Required task workflow"]
    T28 --> T19["0019 Sprint group order"]
    T19 --> T29["0029 Workflow migrations"]
    T27 --> T20["0020 Custom fields"]
    T18 --> T25["0025 Permissions"]
    T23["0023 pre-commit hook, in B"] --> T25
```

Task 0018 can start before B ships. Task 0027 keeps card behavior unchanged, apart from one sprint sync fix, and prepares the code that tasks 0028, 0019, and 0020 extend. Task 0025 also needs the pre-commit hook from B.
## Linked epics
- has parent [EPIC-TTRACK-0005](EPIC-TTRACK-0005.md) B Commit tracker changes through the Git hooks
## Tasks
- [TASK-TTRACK-0018](../all_tasks/TASK-TTRACK-0018.md) Load the tracker configuration in the v2 model and remove the v1 reader
- [TASK-TTRACK-0019](../all_tasks/TASK-TTRACK-0019.md) Order sprint status groups by project and sprint state
- [TASK-TTRACK-0020](../all_tasks/TASK-TTRACK-0020.md) Check custom fields and write their creation defaults
- [TASK-TTRACK-0025](../all_tasks/TASK-TTRACK-0025.md) Classify changes into logical actions and check grants
- [TASK-TTRACK-0027](../all_tasks/TASK-TTRACK-0027.md) Reorganize field rules, sprint groups, and card checks for configured values
- [TASK-TTRACK-0028](../all_tasks/TASK-TTRACK-0028.md) Require the task workflow in the tracker configuration
- [TASK-TTRACK-0029](../all_tasks/TASK-TTRACK-0029.md) Migrate cards through versioned task workflow changes
- [TASK-TTRACK-0035](../all_tasks/TASK-TTRACK-0035.md) Migrate sprint groups when a task status is added
## Comments
<!-- ### COMMENT -->
