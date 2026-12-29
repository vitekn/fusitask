# B Commit tracker changes through the Git hooks

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | EPIC-TTRACK-0005 |
| FIELD_ASSIGNEE | |

## Description

Deliver [milestone B](../../docs/technical-specification.md#11-incremental-implementation-and-integration): an ordinary `git commit` applies changed cards, checks them, and stages the result in standalone, submodule, and embedded trackers. The card comparison and entity handlers from milestones A and A.1 already run through `list_entity_ids.py --compare`. They cover reciprocal task and epic links, epic membership, user profile lists, sprint assignee write-back, active sprint grouping, and sprint state changes from the project lists. This epic runs them from the hooks and adds the relationship rules B still lacks. Reading the configuration and checking grants follow in [B.1](EPIC-TTRACK-0006.md).

### Commit flow after this epic

```mermaid
flowchart TD
    commit["git commit"] --> hook["pre-commit resolves ttrack.trackingRoot"]
    hook --> guard["Reject unmerged paths, symlinks, and submodules in the data directories"]
    guard --> sync["sync_card_changes applies each changed card"]
    sync --> validate["validate_cards checks the whole tracker"]
    validate --> stage["The hook stages the tracker data directories"]
```
### Delivery sequence

| Task | Scope | Status |
| --- | --- | --- |
| `TASK-TTRACK-0021` | Apply sprint membership edits from the task and remove backlog entries on activation | Done |
| `TASK-TTRACK-0022` | Reject a second parent and cycles in epic trees | Done |
| `TASK-TTRACK-0023` | Apply card changes from the pre-commit hook and stage the tracker | Done |
| `TASK-TTRACK-0024` | Install the client hooks with `--tracking-root` | Done |
| `TASK-TTRACK-0026` | Document the hook workflow and refresh the skill | Done |

```mermaid
flowchart LR
    T23["0023 pre-commit hook"] --> T24["0024 Installer"]
    T23 --> T26["0026 Workflow guide and skill"]
    T24 --> T26
    T21["0021 Task-side sprint edits"]
    T22["0022 Epic tree checks"]
```

Tasks 0021, 0022, and 0023 can start in parallel. Each task ships with its tests and updates the format guide for the behavior it adds. Milestone E adds `pre-rebase`, `post-rewrite`, and `pre-push`.
## Linked epics
- [EPIC-TTRACK-0006](EPIC-TTRACK-0006.md)
- [EPIC-TTRACK-0007](EPIC-TTRACK-0007.md)
- [EPIC-TTRACK-0009](EPIC-TTRACK-0009.md)
- [EPIC-TTRACK-0010](EPIC-TTRACK-0010.md)
## Tasks
- [TASK-TTRACK-0021](../all_tasks/TASK-TTRACK-0021.md) Apply sprint membership edits from the task and remove backlog entries on activation
- [TASK-TTRACK-0022](../all_tasks/TASK-TTRACK-0022.md) Reject a second parent and cycles in epic trees
- [TASK-TTRACK-0023](../all_tasks/TASK-TTRACK-0023.md) Apply card changes from the pre-commit hook and stage the tracker
- [TASK-TTRACK-0024](../all_tasks/TASK-TTRACK-0024.md) Install the client hooks with --tracking-root
- [TASK-TTRACK-0026](../all_tasks/TASK-TTRACK-0026.md) Document the hook workflow and refresh the skill
- [TASK-TTRACK-0037](../all_tasks/TASK-TTRACK-0037.md) Keep a sprint's state in agreement with its project list
## Comments
<!-- ### COMMENT -->
