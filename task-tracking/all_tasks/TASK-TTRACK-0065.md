# Keep comment IDs unique without reading other cards

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0065 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Today only a draft `### COMMENT` heading gets a new UUID. A record copied from another card keeps its ID, so only `validate_cards`, which reads every card, finds the duplicate. Make the commit generate every new comment ID instead.

### Implementation

1. In `card_changes.py`, compare the comment IDs of each card that has a committed version with the committed card's, ignoring case. Report each committed ID missing from the working card at its `## Comments` heading, naming the ID: deleting a committed record or changing its ID is an error.
2. Add `CommentSection.renew_ids(ids)`, which gives each record in `ids` a new `COMMENT-<uuid4>` heading and keeps every other line and its source line number, like `fill_drafts`. Call it for each record whose ID the committed card lacks, and for every record of a new card.
3. Update the comment rules in the starter's `docs/format.md`, "Comments" in `technical-specification.md`, and the comments bullet of `product/git-store/skills/task-tracker/SKILL.md`: a record written with an ID the card has not committed gets a new one, and a committed record cannot be deleted.
### Tests

- A record copied with its ID from another task gets a new ID, and the other task keeps its record unchanged.
- A committed record whose ID is edited, and a deleted committed record, are each reported at `## Comments` with the committed ID, and the commit stops at that card.
- A committed record whose body is edited keeps its ID.
- A new card holding complete records gets a new ID for each of them.
### Delivery

A commit keeps comment IDs unique by generating them, without reading other cards. `validate_cards` still reports a duplicate that arrives without the hooks.
### Notes

A copied record keeps its author line and time; checking the author is out of scope.
## Epics
- [EPIC-TTRACK-0010](../all_epics/EPIC-TTRACK-0010.md)
## Depends on
- blocks [TASK-TTRACK-0067](TASK-TTRACK-0067.md) Check only the changed cards on commit
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
