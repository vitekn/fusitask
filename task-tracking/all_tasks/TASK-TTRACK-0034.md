# Document comments in task and epic cards

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0034 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Describe one set of comment rules for task and epic cards in the guides, the specification, and the task-tracker skill.

### Implementation

1. In `product/git-store/starter/docs/format.md`, add final `## Comments` to the Epic row of the reserved-section table, and start the Comments section with "A task or epic comment".
2. In `product/git-store/starter/docs/workflows.md`, make "Add a comment" append to a task's or epic's `## Comments`.
3. In `technical-specification.md`, update the §4 Epic row, the template paragraph, and the Comments subsection. Moving a comment to another card is not supported.
4. In `product/git-store/skills/task-tracker/SKILL.md`, make the comment bullet cover tasks and epics.
### Delivery

Contributors and agents find the comment workflow for epics in the same places as for tasks.
## Epics
- [EPIC-TTRACK-0007](../all_epics/EPIC-TTRACK-0007.md)
## Depends on
- is blocked by [TASK-TTRACK-0030](TASK-TTRACK-0030.md) Read and write comment records in task and epic cards
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
