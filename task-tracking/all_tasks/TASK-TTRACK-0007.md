# Exercise the Python core on our development tracker

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0007 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description
### Implementation

1. Add the working-tree exercise and invocation to `task-tracking/projects/TTRACK/readme.md` once the Python APIs land. Load the embedded `task-tracking/` directory, look up a canonical task through its epic and sprint, and inspect its prerequisites and backlinks.
2. Use a temporary copy to create a task from the shipped template, change its status with the patch API, add both sprint links, and reload the index. Surface any format gaps with a concrete tracker task and a reproducing example.
### Tests

- Confirm the live checkout can be read. After reloading the temporary copy, look up the new task by ID and through the sprint to confirm both return the updated status. Verify the task still links back to the sprint.
### Delivery

Run the [tracker exercise](../projects/TTRACK/readme.md#exercise-the-python-core) to read the live index and verify task edits and sprint links in a temporary copy.
## Epics
- [EPIC-TTRACK-0003](../all_epics/EPIC-TTRACK-0003.md)
## Depends on
- is blocked by [TASK-TTRACK-0002](TASK-TTRACK-0002.md) Package the starter and entity templates
- is blocked by [TASK-TTRACK-0005](TASK-TTRACK-0005.md) Apply focused edits without rewriting Markdown
- is blocked by [TASK-TTRACK-0006](TASK-TTRACK-0006.md) Index canonical entities and relationships in a checkout
## Sprints

### Active
### Completed
- [SPRINT-TTRACK-0001](../all_sprints/SPRINT-TTRACK-0001.md) Foundation sprint [CLOSED]
### Backlog
## Comments
<!-- ### COMMENT -->
