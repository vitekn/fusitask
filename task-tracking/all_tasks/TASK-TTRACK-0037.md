# Keep a sprint's state in agreement with its project list

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0037 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

A sprint's `FIELD_STATE` must match the project list that holds it ([§4](../../docs/technical-specification.md#4-storage-and-document-grammar)), and moving its row between the lists changes the state ([§8](../../docs/technical-specification.md#close-and-reopen-a-sprint)). Editing `FIELD_STATE` by hand breaks this without an error:

| Edit in one commit | Result today |
| --- | --- |
| Set `FIELD_STATE` to `CLOSED` and leave the row in `active.md` | The commit passes. `active.md` lists a closed sprint with an empty `FIELD_CLOSED_AT`. |
| Move the row and set `FIELD_STATE` to match | The commit passes. The members' backlinks stay in the old list under `## Sprints`. |
| Move a closed sprint's row to `backlog.md` and set `FIELD_STATE` to `OPEN` | The commit passes and keeps `FIELD_CLOSED_AT`. Moving only the row is refused. |

`validate_cards` never compares the state with the lists. `SprintEntity.change_state` reads the previous state from the working card, so after a hand edit it finds no change and skips the members.

### Implementation

1. In `validate_cards` (`validate.py`), compare the `FIELD_STATE` of each sprint in a `SprintListEntity` with the list's `sprint_state`. Report a difference at the sprint's `FIELD_STATE` row, name the list and its state, and say to move the row to change the state. Skip a sprint whose card cannot be read, which has its own message. A sprint in no list still passes.
2. In `SprintEntity.change_state` (`model/entities/sprint_entity.py`), load the member tasks even when `FIELD_STATE` already holds the new state. Remove each member's backlink from every `## Sprints` list other than the new state's, then add it there.
3. In the same method, refuse `OPEN` when `FIELD_CLOSED_AT` has a value, as well as when the state is `CLOSED`.
4. Add the new check to "Sprints and sprint lists" in the starter's `docs/format.md`, to §8 of `technical-specification.md`, and to the lists of checks in `CONTRIBUTING.md` and `product/git-store/README.md`.
### Tests

- Changing only `FIELD_STATE` on a sprint in `active.md` stops the commit at that row. Moving the sprint's row to `completed.md` then closes it, with the closure time and the members' backlinks under `### Completed`.
- Moving the row and setting `FIELD_STATE` together gives the same members' backlinks as moving only the row, for starting, returning to the backlog, closing, and reopening.
- Starting a sprint this way removes its members from every other backlog sprint.
- Moving a closed sprint's row to `backlog.md` is refused with and without a `FIELD_STATE` edit.
- Applying such an edit twice before committing changes nothing the second time, including `FIELD_CLOSED_AT`.
- A sprint that no list names passes the check.
### Delivery

A commit can no longer leave a sprint's state and its list in disagreement, and a hand-set `FIELD_STATE` no longer leaves stale backlinks. A tracker that already holds such a disagreement is refused on its next commit until the row is moved or the state is set back. This repository's tracker has none.
### Notes

Backlinks left in the wrong list by earlier commits are not detected or repaired.
## Epics
- [EPIC-TTRACK-0005](../all_epics/EPIC-TTRACK-0005.md)
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
