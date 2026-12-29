# Add a history table for the links

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0104 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Add `links_history`, with one row for each link that a card gained or lost. This lists the tasks that joined a sprint after it started:

```sql
SELECT h.target, h.modified_at
FROM sprints s JOIN links_history h ON h.source = s.id
WHERE s.id = 'SPRINT-FOO-0001' AND h.section = 'Tasks' AND h.change = 'added' AND h.modified_at > s.start_time
```

### Implementation

1. In `query.py`, also keep the last links of each card while going through its versions. Add an `added` or a `removed` row for each link that differs, with the same time, commit, and author as a field change in that version. Treat the cards on disk in the same way.
2. Add the table to the starter's `docs/workflows.md`. Add queries to "Make a report from the history" for the tasks that joined a sprint late, and for the status of a sprint's tasks when it closed, which joins `links` with `tasks_history`. Update the `task-tracker` skill and `CHANGELOG.md`.
### Tests

- A link that is added, removed, and added again has three rows. A changed role has a `removed` and an `added` row.
- A commit that changes only a card's links adds no row to the history of its fields.
- For every card in this tracker, the links whose last row is `added` are its rows in `links`.
- A task whose row moves to another status group of its sprint adds no row.
### Delivery

Reports can show how the scope of a sprint or an epic changed.
## Epics
- [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md)
## Depends on
- is blocked by [TASK-TTRACK-0101](TASK-TTRACK-0101.md) Join cards through a links table
- is blocked by [TASK-TTRACK-0103](TASK-TTRACK-0103.md) Add history tables for the card fields
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
