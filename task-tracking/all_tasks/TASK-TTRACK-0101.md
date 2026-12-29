# Join cards through a links table

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0101 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Add the `links` table, so that a query can follow a card's links. This lists the unfinished tasks of an epic:

```sql
SELECT t.id, t.title, t.status
FROM links l JOIN tasks t ON t.id = l.target
WHERE l.source = 'EPIC-FOO-0001' AND l.section = 'Tasks' AND t.status <> 'DONE'
```

### Implementation

1. In `query.py`, also match the list items that name a task, epic, or sprint in the `git grep` of `build_database()`.
2. Read the links in every section except `## Fields`, `## Description`, and `## Comments`, outside code blocks. Fill `links` as [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md) describes it, with the text before the link as `role`.
3. Add an index on the `id` of each card table and on `links.source`.
4. Add the table to the starter's `docs/workflows.md`, with queries for the tasks of an epic, the tasks of the running sprints, and what blocks a task. Use them in the `task-tracker` skill, and update `CHANGELOG.md`.
### Tests

- For every card in this tracker, `links` holds the same links and roles as `ObjectStorage`.
- A link in a description, a comment, or a code block adds no row.
- A query joins a sprint with its tasks and their assignees' names from `users`.
### Delivery

One query answers questions that span several cards, such as what is left in an epic or a sprint.
## Epics
- [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md)
## Depends on
- is blocked by [TASK-TTRACK-0098](TASK-TTRACK-0098.md) Run SELECT * on the card tables
- blocks [TASK-TTRACK-0102](TASK-TTRACK-0102.md) List the tasks that are ready to start
- blocks [TASK-TTRACK-0104](TASK-TTRACK-0104.md) Add a history table for the links
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
