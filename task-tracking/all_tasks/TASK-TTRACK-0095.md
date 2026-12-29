# Show how to make reports from the Git history

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0095 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

The mission promises reports without an export: ask an agent, or write a short script. Show both in the workflow guide, with an example that works.

### Implementation

1. In the starter's `docs/workflows.md`, add "Make a report from the history".
2. Give three questions for an agent, such as "What did we finish each week this month?", "Which tasks moved back from DONE?", and "What did Ana work on last week?".
3. Add a Python script of about 15 lines that counts the tasks finished each week. It reads `git log -p` for `all_tasks/`, follows the changes of `FIELD_STATUS` in each card, and uses only the standard library.
4. Say what the history cannot show. It holds only committed changes, so a report on how long work took needs a commit when a task starts and another when it ends.
### Tests

- A test runs the script from the guide in a repository with known commits and compares the counts. It covers a task that is created as `DONE`, one that goes back to `TODO`, and one that changes status twice in a week.
### Delivery

A user can copy a working report and change it.
### Notes

A trial script on this tracker counted the 74 finished tasks correctly. 60 of them went from `TODO` to `DONE` in one commit, so their duration is unknown.
## Epics
## Depends on
- relates to [TASK-TTRACK-0084](TASK-TTRACK-0084.md) Rename the product to Fusitask and put its mission in the README
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
