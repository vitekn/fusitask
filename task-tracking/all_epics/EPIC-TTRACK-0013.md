# Query the tracker with SQL

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | EPIC-TTRACK-0013 |
| FIELD_ASSIGNEE | |

## Description

To answer "what is Ana working on?" or "what can I start next?", people and agents read cards one by one or run `git grep`. A search cannot combine cards, and it takes the sample cards in code blocks for real ones.

Add `fusitask.py --query`, which runs one SQL `SELECT` over the cards. `git grep` reads the title, field, and link lines, and Python's built-in SQLite runs the query on them in memory. There is no stored index to update and nothing new to install.

```sh
python3 git-store/fusitask.py --query "SELECT id, title FROM tasks WHERE status = 'TODO' AND assignee = 'Ana_Silva'"
```

### Tables

| Table | Columns |
| --- | --- |
| `tasks` | `id`, `title`, `assignee`, `status`, and the custom task fields |
| `epics` | `id`, `title`, `assignee`, and the custom epic fields |
| `projects` | `id`, `title`, `shortname`, `assignee`, and the custom project fields |
| `sprints` | `id`, `title`, `state`, `start_time`, `duration`, `end_time`, `closed_at` |
| `users` | `id`, `title`, which is the person's name |
| `links` | `source`, `section`, `role`, `target` |
| `ready_tasks` | A view with the columns of `tasks`: the tasks that can start now |
| `tasks_history`, `epics_history`, `projects_history`, `sprints_history`, `users_history` | The columns of the table without `_history`, and `modified_at`, `commit_id`, `author` |
| `links_history` | The columns of `links`, and `change`, `modified_at`, `commit_id`, `author` |

A history table has one row for each change of a card:

```sql
SELECT modified_at, status FROM tasks_history
WHERE id = 'TASK-FOO-0001' AND modified_at > '2026-12-01'
```

| modified_at | status |
| --- | --- |
| 2026-12-12T08:08:26Z | TODO |
| 2026-12-12T08:37:53Z | IN_PROGRESS |

Both kinds of table join in one statement. This lists the unfinished tasks that have not changed since 15 December:

```sql
SELECT t.id, t.title, max(h.modified_at) AS last_change
FROM tasks t JOIN tasks_history h ON h.id = t.id
WHERE t.status <> 'DONE'
GROUP BY t.id HAVING last_change < '2026-12-15'
```
### Contracts

- A field's column is its name in lower case without `FIELD_`, such as `due` for `FIELD_DUE`. A custom field whose column name is already taken keeps its full name, such as `field_title`. Every field in `CONFIG/*-fields.md` has a column, even when no card uses it.
- Values are text as written on the card. An empty value is `NULL`. An `integer` field is a number, because SQLite would sort the text `9` after `10`.
- `LIKE` ignores the case of all letters, not only the English ones.
- `links` has one row for each link written on a card, so a relationship that both cards hold appears twice. `section` is the heading above the link, such as `Depends on`. `role` is the text before the link, such as `is blocked by`, or `NULL`.
- The tables without `_history` hold the card files on disk, with uncommitted edits. They hold rows in the form a commit writes, and leave out drafts that have no number yet and cards in `archive/`.
- A history row is added when a column of the card changes, and holds all its columns after the change. `modified_at` is the time of the commit, in UTC and written as in the sprint fields. `commit_id` and `author` name the commit.
- A change that is not committed yet has the time of the query as `modified_at`, and no `commit_id` or `author`. So every card has a history, and its last row equals its row in the table without `_history`.
- The rows of one card have increasing times. When a commit is not later than the card's previous change, as when `git publish` replays several commits within a second, its row gets the time one second after that change. `max(modified_at)` then always finds the last row.
- `links_history` has one row for each link that a card gained or lost, with `added` or `removed` in `change`.
- A card that no longer exists keeps its history. Join with the table without `_history` to leave it out.
- History uses the columns of today's configuration. A renamed status keeps its old name in old rows.
- A query never writes a file. Only a single `SELECT` runs, so an agent can be allowed to run the command without asking.
- The workflow guide documents the tables, and the changelog lists every change to their names.
### Delivery sequence

Work from top to bottom. SQLite understands the whole `SELECT` language from the first task on, so each later task adds the data and the rules that its kind of query needs.

| Task | Adds | Example that works afterwards |
| --- | --- | --- |
| `TASK-TTRACK-0098` | The SQL engine and the five card tables | `SELECT * FROM tasks` |
| `TASK-TTRACK-0099` | Custom fields as columns | `SELECT id, title, priority FROM tasks` |
| `TASK-TTRACK-0100` | Reliable conditions on text and times | `SELECT id FROM tasks WHERE title LIKE '%address%'` |
| `TASK-TTRACK-0101` | The `links` table | `SELECT t.id FROM links l JOIN tasks t ON t.id = l.target` |
| `TASK-TTRACK-0102` | The `ready_tasks` view | `SELECT id, title FROM ready_tasks` |
| `TASK-TTRACK-0103` | History of the card fields | `SELECT modified_at, status FROM tasks_history` |
| `TASK-TTRACK-0104` | History of the links | `SELECT target, change, modified_at FROM links_history` |

```mermaid
flowchart LR
    T98["0098 SELECT *"] --> T99["0099 Columns"]
    T98 --> T100["0100 WHERE"]
    T98 --> T101["0101 Links"]
    T101 --> T102["0102 Ready tasks"]
    T99 --> T103["0103 Field history"]
    T101 --> T104["0104 Link history"]
    T103 --> T104
```

The arrows show what a task needs from another. 0103 uses the column list of 0099. 0104 adds the links of 0101 to the history of 0103. 0099, 0100, and 0101 need only the engine.
### Notes

A trial of this design on this tracker gave the same statuses, dependencies, and ready tasks as the card model. On 10,000 generated tasks of about 5 KB, a query took 1 second, and parsing every card with the card model took 9 seconds. The history tables gave the same weekly counts as the report script in the workflow guide. They took 0.2 seconds for the 548 card versions of this tracker, and 4 seconds for 9,000 generated ones.

JSON output stays in the [roadmap](../../docs/roadmap.md#3-versioned-json-output). Descriptions and comments are not in the tables: use `git grep` and `git log` for those.
## Linked epics
## Tasks
- [TASK-TTRACK-0098](../all_tasks/TASK-TTRACK-0098.md) Run SELECT * on the card tables
- [TASK-TTRACK-0099](../all_tasks/TASK-TTRACK-0099.md) Select columns, including custom fields
- [TASK-TTRACK-0100](../all_tasks/TASK-TTRACK-0100.md) Filter the cards with WHERE
- [TASK-TTRACK-0101](../all_tasks/TASK-TTRACK-0101.md) Join cards through a links table
- [TASK-TTRACK-0102](../all_tasks/TASK-TTRACK-0102.md) List the tasks that are ready to start
- [TASK-TTRACK-0103](../all_tasks/TASK-TTRACK-0103.md) Add history tables for the card fields
- [TASK-TTRACK-0104](../all_tasks/TASK-TTRACK-0104.md) Add a history table for the links
## Comments
<!-- ### COMMENT -->
