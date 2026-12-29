# Select columns, including custom fields

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0099 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Add the custom fields of `CONFIG/*-fields.md` as columns, so that a query can pick any field:

```sql
SELECT id, title, priority FROM tasks ORDER BY priority
```

### Implementation

1. In `query.py`, add `table_columns(configuration)`, which returns the column names and types of each table. After the built-in columns, list the fields that `load_configuration()` declares for tasks, epics, and projects, with the names that [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md) gives them.
2. Give `integer` fields the type `INTEGER` and all others `TEXT`. Without this, `9` sorts after `10`, and conditions compare numbers as text.
3. Quote the column names in `CREATE TABLE`, because a field can be named `FIELD_ORDER`. Read `\|` in a value as `|`.
4. In the starter's `docs/workflows.md`, add how a field name becomes a column name, with an example. Update `CHANGELOG.md`.
### Tests

- A query prints the chosen columns in the order it names them. An unknown column returns 1 and is named in the error.
- A declared field that no card uses is `NULL` in every row.
- An `integer` field sorts `9` before `10`, and `\|` in a value is printed as `|`.
- `FIELD_TITLE` becomes `field_title` beside the card's `title`. `FIELD_ORDER` can be selected as `"order"`.
### Delivery

Every field of a card can be selected. In a tracker with custom fields, `SELECT *` prints more columns than before.
## Epics
- [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md)
## Depends on
- is blocked by [TASK-TTRACK-0098](TASK-TTRACK-0098.md) Run SELECT * on the card tables
- blocks [TASK-TTRACK-0103](TASK-TTRACK-0103.md) Add history tables for the card fields
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
