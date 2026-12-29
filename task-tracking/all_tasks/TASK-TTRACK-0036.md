# Write card fields as a table and migrate trackers by code version

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0036 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Replace the `{FIELD_NAME}:{VALUE}` rows with a Markdown table, which renders as a table in any Markdown viewer:

```markdown
## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-FOO-0001 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description
```

A comment shows its author and creation time on one line instead of field rows:

```markdown
### COMMENT-223c1add-42e7-413d-8c14-b89964918a97

_**Victor Nikiforov** / 2026-12-18T10:52:53Z_

The comment body.
```

The new code cannot read cards in the old format, so the same release adds migrations by code version. Each tracker records the version that wrote its files in `CONFIG/code-version`, a file holding one integer. A missing file means version 0, the current format. The table format is version 1. The first commit after a code update migrates the tracker when its committed version is behind the code.

### Migration rules

- A migration step moves a tracker from one version to the next: v0 to v1, v1 to v2, and so on. The code version is the number of steps.
- A tracker several versions behind replays each missing step in order. From v0 to v3, that is v0 to v1, v1 to v2, and v2 to v3.
- A migration commit has no other change in the tracker data directories. Product code, templates, and guides can change in the same commit.
- A step trusts the committed files. It edits their text without entity classes or other `ttrack_git.model` code, so later model changes cannot break it. A released step is never edited.
### Implementation

1. In `model/fields.py`, add `field_row(name, value)`, which returns `| NAME | value |`, or `| NAME | |` for an empty value, and writes `|` inside a value as `\|`. Make `_match_field_row` read that row: split at unescaped pipes, trim both cells, and turn `\|` back into `|`. Remove the colon, brace, and bracket spellings.
2. Build every field row with `field_row`: `Field.normalized` and the `from...` constructors in `model/fields.py`, `date_forms.py`, `custom_fields.py`, `in_sprint_task_link.py`, `sprint_entity.py`, `create_project.py`, `drafts.py`, and the status row in `migration.py`. Update the rows quoted in error messages.
3. In `FieldSection`, require the `| Name | Value |` header and a delimiter row before the first field. Accept any cell padding and delimiter width, since editors realign tables. Write the canonical table with a blank line before and after it.
4. In `_read_comment` and `fill_drafts`, replace the `FIELD_AUTHOR` and `FIELD_CREATED_AT` rows with the line `_**<author>** / <UTC timestamp>_` between blank lines. The author is the account ID with underscores written as spaces; reading turns the spaces back into underscores, so `Victor Nikiforov` is `Victor_Nikiforov`. Keep the checks on both values. Report a missing or malformed line with the expected form.
5. Add the package `ttrack_git/code_migration/`, with one file per step named `migration<from>_<to>.py`. Each file defines `migrate(tracking_root)`, which edits the tracker's files in place. `code_migration/__init__.py` lists the steps in order in the tuple `MIGRATIONS` and sets `CODE_VERSION` to `len(MIGRATIONS)`. Add `ttrack_git.code_migration` to `packages` in `pyproject.toml`.
6. Add the v0 to v1 step in `code_migration/migration0_1.py`. In each live card, convert the rows of the first `## Fields` section to a table and the two rows of each comment record to its author line, skipping fenced code. Accept every v0 spelling: split at the first colon, trim, and remove one pair of braces or brackets. Leave existing tables and author lines, all other text, and line endings unchanged.
7. Add `migrate_code_version(tracking_root)` in `code_migration/__init__.py`. It returns the committed version when the commit is a migration, otherwise None:
   - Read `CONFIG/code-version` from `HEAD`. Return None when the version equals `CODE_VERSION`, or when `HEAD` has no tracker, after checking that the working file holds `CODE_VERSION`. Raise `ValueError` asking to update `git-store/` when the version is higher.
   - Check out `HEAD` with `historical_tracking_root`, run `MIGRATIONS[version:]` there, and write `CODE_VERSION` to its `CONFIG/code-version`.
   - Raise `ValueError` listing each working file in `DATA_DIRECTORIES`, untracked and deleted files included, that matches neither `HEAD` nor the migrated result. Write nothing in that case.
   - Otherwise copy the migrated files to the working tree and return the old version. A second run before the commit changes nothing.
8. In `pre_commit`, call `migrate_code_version` after `_blocked_paths` and before `place_all_drafts`. After a migration, print the old and new versions, skip drafts, `sync_card_changes`, and `validate_cards`, and stage the data directories. Do the same in `ttrack.py --compare`, without staging.
9. Make the other `ttrack.py` modes and `create-project.py` stop with an error when the working `CONFIG/code-version` differs from `CODE_VERSION`.
10. Add `CONFIG/code-version` to the starter and convert the starter templates to tables.
11. Describe the table format, the comment author line, and the migration rules in the starter's `README.md`, `docs/format.md`, and `docs/workflows.md`, in `technical-specification.md` §4, §5, and §9, in `architecture.md`, and in the task-tracker skill. In "Upgrade the tools" of `product/tracker-repo/README.md`, add copying changed templates and committing the upgrade without card edits.
### Tests

- Cards and sprint schedules read and write as tables. An empty value, a value containing `|`, and a realigned table are read correctly, and writing the card again changes nothing.
- A comment author line gives the account ID and time, and a draft comment is completed with that line. A comment without it is reported from its heading.
- A missing table header and an old `{FIELD_ID}:{...}` row are reported at their line.
- A commit on a v0 tracker converts every card and comment, adds `CONFIG/code-version` with `1`, and stages them. `validate_cards` then passes, and the next ordinary commit applies card edits.
- The v0 to v1 step converts brace, bracket, and bare rows, keeps CRLF endings, and leaves field rows inside fenced code as written.
- With three test steps, a v0 tracker runs all three in order, and a v2 tracker runs only the third.
- A changed, untracked, or deleted card in a migration commit is listed, and no file is written. Changed product code outside the data directories is accepted.
- Running `--compare` and then committing produces the same migration.
- A tracker version above `CODE_VERSION` is refused.
- The starter's `CONFIG/code-version` equals `CODE_VERSION`, and the first commit of a shipped tracker runs no migration.
### Delivery

The commit that ships this code also migrates `task-tracking/` to version 1. Set this task to `DONE` in a separate commit. Other trackers migrate in the commit that replaces their `git-store/`. Later format changes add one file, such as `migration1_2.py`, and its entry in `MIGRATIONS`.
### Notes

- `configVersion` still numbers the task workflow, and `formatVersion` stays 1. Neither selects a code migration.
- Migrate an open branch in its own commit before merging it with a migrated branch.
## Epics
- [EPIC-TTRACK-0001](../all_epics/EPIC-TTRACK-0001.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
