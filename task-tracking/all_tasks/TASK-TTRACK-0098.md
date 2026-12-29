# Run SELECT * on the card tables

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0098 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Add `fusitask.py --query "<SELECT>"` with the five card tables of [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md) and their built-in columns. `SELECT * FROM tasks` then prints every task.

### Implementation

1. Add `fusitask/query.py` with `build_database(tracking_root)`, which returns an in-memory `sqlite3` connection. Read the task, epic, sprint, user, and project cards with one `git grep` through `run_git()`. Match the level-one and level-two headings, the code fences, and the `FIELD_` rows.
2. Pass `--untracked --text --no-color --no-column --no-recurse-submodules -z -n -E` to `git grep`. Without them, the user's Git settings change the output, and `submodule.recurse` makes the command fail. Exit status 1 means that no line matched, which gives empty tables.
3. Make a `DocumentText` from each card's lines, and find its headings and code blocks with `heading_lines()` and `fenced_blocks()`. The first level-one heading is the title. Read fields only under `## Fields`, outside code blocks. Take the ID from the file path, and skip a file whose name is not an ID.
4. Create `tasks`, `epics`, `projects`, `sprints`, and `users` with their built-in columns as `TEXT`. Store an empty value as `NULL`.
5. After filling the tables, set an authorizer that allows only `SQLITE_SELECT`, `SQLITE_READ`, `SQLITE_FUNCTION`, and `SQLITE_RECURSIVE`. `PRAGMA query_only` is not enough: `ATTACH` and `VACUUM INTO` still create files.
6. In `fusitask.py`, add `--query SQL` to the modes and log only warnings. Print the column names and then the rows, separated by tabs, with nothing for `NULL`. Print an SQL error to stderr and return 1. Import `query.py` only for this mode, so that the others still run on a Python built without SQLite.
7. Add "Query the tracker" with the five tables to the starter's `docs/workflows.md`. Update `CHANGELOG.md`, and add `query.py` and `--query` to the component table in `docs/technical-specification.md`.
### Tests

- For each table, `SELECT *` gives the titles and built-in fields that `ObjectStorage` reads from this tracker.
- An uncommitted edit and a new numbered card appear in the result. A deleted card and a draft without a number do not.
- A sample card in a code block adds no field.
- The result is the same with `color.grep`, `grep.lineNumber`, `grep.column`, `grep.fullName`, and `submodule.recurse` set.
- A table without cards prints only its column names. An unknown table returns 1.
- `DELETE`, `ATTACH`, `VACUUM INTO`, and two statements in one query return 1 and create no file.
### Delivery

One read-only command prints any card table. SQLite already accepts other `SELECT` statements on these columns. Custom fields are not in the tables yet.
## Epics
- [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md)
## Depends on
- blocks [TASK-TTRACK-0099](TASK-TTRACK-0099.md) Select columns, including custom fields
- blocks [TASK-TTRACK-0100](TASK-TTRACK-0100.md) Filter the cards with WHERE
- blocks [TASK-TTRACK-0101](TASK-TTRACK-0101.md) Join cards through a links table
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
