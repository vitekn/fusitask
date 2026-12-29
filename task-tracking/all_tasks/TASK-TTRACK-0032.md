# Fill draft comment records from fusitask.account and the commit time

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0032 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Let a contributor write only a `### COMMENT` heading and the body. The hook, or `fusitask.py --compare`, composes the record in task and epic comments.

```markdown
### COMMENT
The address check needs the postcode first.
```

is written as

```markdown
### COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370
{FIELD_AUTHOR}:{ana}
{FIELD_CREATED_AT}:{2026-11-23T09:00:00Z}

The address check needs the postcode first.
```
### Implementation

1. In `model/sections/comment_section.py`, accept a draft record: a level-three heading of exactly `COMMENT`. All of its text after the heading is the body. Keep drafts in `CommentSection.drafts`. Add `fill_drafts(author, created_at)`. It replaces each draft with a `COMMENT-<uuid4>` heading, the `FIELD_AUTHOR` and `FIELD_CREATED_AT` rows, a blank line, and the body as written, through `Section.write_text`. It then parses the filled records into `parsed_comments`.
2. Add `ObjectStorage.account`. It reads `git config --get fusitask.account` once, from the repository that owns the tracking root, and is `None` when the setting is unset.
3. In the `TaskEntity` and `EpicEntity` constructors, call `fill_drafts(factory.account, factory.reference_time)` when the comment section has drafts. Without an account, raise a `ParseError` at the draft heading that asks the contributor to set `fusitask.account`.
4. Describe draft comments in:
   - `starter/docs/format.md`: the Comments section.
   - `starter/docs/workflows.md`: "Add a comment" shows the draft. The manual UUID and `date` commands stay, for contributors who write the full record.
   - `technical-specification.md`: the Comments subsection and the derivable fields.
   - `product/git-store/skills/task-tracker/SKILL.md`: the comment bullet.
### Tests

- With `fusitask.account` set, `--compare` fills a draft in a task and one in an epic. Each gets a UUID heading, the account, and the storage reference time, and the body is unchanged. A second run changes nothing.
- Two drafts in one card get different IDs, and the validator reports no problems.
- A draft body with a `#### Details` heading and a fenced `### Not a comment` keeps them in the body.
- Without `fusitask.account`, the commit is blocked at the draft heading, and no card is written.
- A full record written by hand is kept exactly as written.
### Delivery

Contributors who set `fusitask.account` add a comment by writing `### COMMENT` and the body. Full records written by hand still work.
### Notes

`fusitask.account` is a local claim. The server checks the pusher in milestone F. [TASK-TTRACK-0025](TASK-TTRACK-0025.md) can read the account from `ObjectStorage.account`.
## Epics
- [EPIC-TTRACK-0007](../all_epics/EPIC-TTRACK-0007.md)
## Depends on
- is blocked by [TASK-TTRACK-0030](TASK-TTRACK-0030.md) Read and write comment records in task and epic cards
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
