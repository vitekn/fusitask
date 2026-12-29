# Create each kind of card from its template

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0070 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Create every kind of card the way `tracking/README.md` shows, one at a time, including the mistakes a user makes when copying a template, and fix each card from the publish output alone.

### Implementation

1. Run by hand, publishing after each card: the project with `git-store/create-project.py FOO` and a second project `BAR`; profiles `ana_silva.md` and `Ben_Lee.md`; two epics and three tasks in `FOO`, one task as a draft without a number; a second sprint copied from `templates/sprint.md`. Leave one mistake in each first attempt: an unreplaced `{{TASK_ID}}`, a `FIELD_ID` that differs from the filename, a status outside `taskWorkflow`, an assignee without a profile, and a sprint with a duration but no start. Fix each card from the message only, and record whether the message named the file, the line, and the fix.
2. Add `e2e/test_create_cards.py` with one test per kind that repeats this: the publish with the mistake fails, names the card and line, and pushes nothing, and the publish after the fix commits the card as the guides describe: placed numbers, capitalized profile names, project rows, and backlog listing.
3. Add `seed()` to the harness, which creates the published cards of step 1 without mistakes, for the later scenarios.
### Tests

- Each kind's scenario passes, or fails with a report that shows which message did not lead to the fix.
- `ttrack.py --check` passes after the last publish.
### Delivery

The suite proves that a team can create every kind of card from the shipped templates and guides.
## Epics
- [EPIC-TTRACK-0011](../all_epics/EPIC-TTRACK-0011.md)
## Depends on
- is blocked by [TASK-TTRACK-0069](TASK-TTRACK-0069.md) Ship a tracker and report each step
- blocks [TASK-TTRACK-0071](TASK-TTRACK-0071.md) Link tasks, epics, assignees, and sprints
- blocks [TASK-TTRACK-0072](TASK-TTRACK-0072.md) Build and change epic trees
- blocks [TASK-TTRACK-0073](TASK-TTRACK-0073.md) Write, copy, and refuse comment changes
- blocks [TASK-TTRACK-0074](TASK-TTRACK-0074.md) Change several cards in one publish
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
