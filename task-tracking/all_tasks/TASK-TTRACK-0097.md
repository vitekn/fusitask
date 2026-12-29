# Repair task links that only one card has

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0097 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Each task link belongs on both cards, but 20 links in this tracker are on one card only. 13 `is blocked by` rows have no `blocks` row in the other task, and 7 tasks do not name the epic that lists them. All of them are in the first tasks, which were written by hand before the commit hooks existed.

A commit writes the other end only when a link changes, so these rows stay as they are. Changing the role of such a link stops the commit.

### Implementation

Add the missing rows:

| Task | `blocks` rows under `## Depends on` | Row under `## Epics` |
| --- | --- | --- |
| `TASK-TTRACK-0001` | 0002, 0003 | `EPIC-TTRACK-0001` |
| `TASK-TTRACK-0002` | 0007 | `EPIC-TTRACK-0001` |
| `TASK-TTRACK-0003` | 0004, 0005, 0006, 0008 | `EPIC-TTRACK-0002` |
| `TASK-TTRACK-0004` | 0006 | `EPIC-TTRACK-0002` |
| `TASK-TTRACK-0005` | 0007, 0008 | `EPIC-TTRACK-0002` |
| `TASK-TTRACK-0006` | 0007, 0008 | `EPIC-TTRACK-0003` |
| `TASK-TTRACK-0007` | | `EPIC-TTRACK-0003` |
| `TASK-TTRACK-0008` | 0010 | |
### Delivery

Every task link and epic membership in this tracker is on both cards, and a commit can change the role of any task link.
### Notes

`fusitask.py --check` does not report such links. The commit hooks write both ends of a new link, so only a commit made without them can leave one.

Sprint memberships and links between epics are out of scope. This tracker has no one-sided ones.
## Epics
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
