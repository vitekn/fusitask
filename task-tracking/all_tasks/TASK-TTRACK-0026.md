# Document the hook workflow and refresh the skill

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0026 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Once the hooks and installer ship, the guides and the skill should describe committing instead of running `--compare`. [§3 Contributor instructions](../../docs/technical-specification.md#contributor-instructions-and-ai-skill) lists the guides.

### Implementation

1. Add `product/git-store/starter/docs/workflows.md`. It covers creating a project, finding a task, updating its fields and comments, sprint and epic membership, and dependencies, reviewing the working tree before a commit, reading hook errors, and fetching, rebasing, and pushing with native Git.
2. Add `product/ship_product.py [destination]`, which copies `git-store/` and the starter as `tracking/` into an empty folder, with `product/tracker-repo/README.md` as its readme. That readme covers `git init`, the installer step for each clone, and using the tracker as a submodule. The starter `README.md` starts at creating the first project.
3. In `product/git-store/skills/task-tracker/SKILL.md`, replace the `--compare` step with committing through the hooks, and keep `ttrack.py --compare` as a preview for a checkout without hooks.
4. Install the hooks in this checkout with `--tracking-root task-tracking`. Update `README.md`, `product/git-store/README.md`, and the TTRACK project readme to commit instead of running `--compare`. Update the B and M rows of [§11](../../docs/technical-specification.md#11-incremental-implementation-and-integration).
### Tests

- In a temporary tracker installed with the installer, the starter quick start commits with the sprint row, the epic membership, the project lists, and the task backlinks in agreement, and starting the sprint updates the task backlink.
- A shipped tracker runs the hooks from its own `git-store/` copy in every clone, and shipping refuses a folder that is not empty.
- Embedded and submodule trackers install and commit through the hooks.
## Epics
- [EPIC-TTRACK-0005](../all_epics/EPIC-TTRACK-0005.md)
## Depends on
- is blocked by [TASK-TTRACK-0023](TASK-TTRACK-0023.md) Apply card changes from the pre-commit hook and stage the tracker
- is blocked by [TASK-TTRACK-0024](TASK-TTRACK-0024.md) Install the client hooks with --tracking-root
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
