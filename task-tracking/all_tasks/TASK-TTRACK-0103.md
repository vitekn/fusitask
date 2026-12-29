# Add history tables for the card fields

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0103 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Add `tasks_history`, `epics_history`, `projects_history`, `sprints_history`, and `users_history`, with one row for each change of a card, as [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md) describes them:

```sql
SELECT modified_at, status FROM tasks_history
WHERE id = 'TASK-FOO-0001' AND modified_at > '2026-12-01'
```

### Implementation

1. In `query.py`, fill the history tables only when the SQL contains `_history` in any case, because reading the history takes longer. Do it before setting the authorizer: Python 3.10 cannot remove one. Take the columns from `table_columns()`, and add `modified_at`, `commit_id`, and `author`.
2. List the card versions with one `git log --first-parent -m --raw --no-abbrev --no-renames -z --relative --reverse` over the card paths. For each commit, take its ID, commit time, and author. Pass `-c log.showRoot=true`, because that setting can hide the first commit.
3. Read the lines of those versions with the `git grep` of `build_database()`, giving it the blob IDs in place of `--untracked`. Pass at most 500 in one call, because Windows limits the length of a command. Add `--full-name`: in a subfolder, Git otherwise prints each ID as a relative path. Also match the form `{FIELD_NAME}:{VALUE}` of code version 0.
4. Go through the versions from the oldest and keep the last fields of each card. Add a row when they differ. Then compare the cards on disk in the same way, with the time of the query and no commit. Keep the times of each card increasing, as the epic describes. Deleting a card adds no row.
5. In the starter's `docs/workflows.md`, document the tables. Add queries to "Make a report from the history" for the tasks finished each week and the state on a given day. Tell agents about the tables in the `task-tracker` skill, and update `CHANGELOG.md`.
### Tests

- A task that is created and then changes status in two commits has three rows with the right times, commits, and author. A commit that changes only its description adds none.
- An uncommitted status change, and a new card that is not committed, have a last row with the time of the query and no commit.
- For every card in this tracker, the last history row equals its row in the table without `_history`.
- Three status changes committed in the same second, or by a computer with a slow clock, keep their order, and `max(modified_at)` finds the last one.
- Cards committed at code version 0 have their fields.
- A tracker in a subfolder, one with more than 500 card versions, and one with `log.showRoot=false` give complete results.
- The weekly report as a query gives the same counts as the script in the guide.
### Delivery

Reports on the past need no script, and can join the past with the cards on disk.
### Notes

In a shallow clone, the history starts at the oldest commit the clone holds.
## Epics
- [EPIC-TTRACK-0013](../all_epics/EPIC-TTRACK-0013.md)
## Depends on
- is blocked by [TASK-TTRACK-0099](TASK-TTRACK-0099.md) Select columns, including custom fields
- blocks [TASK-TTRACK-0104](TASK-TTRACK-0104.md) Add a history table for the links
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
