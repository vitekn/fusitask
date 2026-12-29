# Filter the cards with WHERE

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0100 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Make conditions on the cards on disk reliable, and make queries the documented way to find a task:

```sql
SELECT id, title FROM tasks
WHERE status = 'TODO' AND assignee IS NULL AND title LIKE '%address%'
```

SQLite evaluates `WHERE` itself, but its `LIKE` ignores case only for English letters: `LIKE 'écran%'` misses the title "ÉCRAN".

### Implementation

1. In `build_database()`, replace the SQL function `like` with a Python function through `create_function("like", 2, ...)`. Translate `%` and `_` to a regular expression, escape the rest, and match the whole text with `re.IGNORECASE | re.DOTALL`. Return `None` when either argument is `None`.
2. In the starter's `docs/workflows.md`, change "Find a task" to queries by status, assignee, and title words. Keep `git grep` for descriptions and comments. Show `IS NULL` for tasks without an assignee.
3. There, compare times with `strftime('%Y-%m-%dT%H:%M:%SZ', 'now')`, for example to list running sprints past their end. `datetime('now')` writes a space instead of the `T`, so it gives wrong results for times of the same day.
4. In the `task-tracker` skill, tell agents to find tasks with `--query` instead of reading every card. Update `CHANGELOG.md`.
### Tests

- `LIKE` finds a title in another case, with English and other letters. `%` and `_` keep their meaning, and a `.` in the pattern matches only a `.`.
- `assignee IS NULL` finds exactly the tasks without an assignee.
- The documented condition finds a running sprint that ended earlier today, and leaves out one that ends later today.
- `GROUP BY status` with `count(*)` counts the tasks of this tracker correctly.
### Delivery

People and agents find current tasks with one query instead of opening cards.
## Epics
- [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md)
## Depends on
- is blocked by [TASK-TTRACK-0098](TASK-TTRACK-0098.md) Run SELECT * on the card tables
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
