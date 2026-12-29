# Check only the changed cards on commit

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0067 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

After applying the changes, the pre-commit hook runs `validate_cards`, which reads every card: 13 seconds per commit at 9,000 cards. Check only the cards the commit changes, and run the full check when the configuration changes or on request.

### Implementation

1. Add an optional `paths` argument to `validate_cards` (`validate.py`). With it, read only those cards and run the checks of a single card: parsing, `FIELD_ID`, `check()`, the task rows of a running sprint, and each link's and assignee's target and path. Check the sprint states of each sprint list in `paths`, and the state of each sprint in `paths` against the project list that names it. Skip the checks of names that differ only in case, of comment IDs, and of the epic tree, which draft placement, [TASK-TTRACK-0065](TASK-TTRACK-0065.md), and the link handlers enforce.
2. In `_apply_changes` (`hooks.py`), pass the cards that differ from `HEAD` after the changes are applied, untracked ones included. Run the full check instead when there is no `HEAD`, or a file under `CONFIG/` or a `projects/<CODE>/config.md` differs from `HEAD`.
3. Add `ttrack.py --check`, which runs the full `validate_cards` on the configured tracker, prints each problem and the totals, and exits with status 1 on a problem.
4. Update the starter's `docs/workflows.md`: the commit checks the changed cards, and `ttrack.py --check` checks the whole tracker after a pull or rebase that brings commits made without the hooks, or in CI. Update the hook descriptions in `product/git-store/README.md`, `CONTRIBUTING.md`, the hooks bullet of `product/git-store/skills/task-tracker/SKILL.md`, `architecture.md`, and the `pre-commit` row and "Validate the full commit candidate" in `technical-specification.md`.
### Tests

- A commit that changes one card passes while an unchanged card holds a problem, and `ttrack.py --check` reports that problem with status 1.
- A sprint card whose `FIELD_STATE` is edited by hand is refused at that row.
- Adding a required field to `CONFIG/task-fields.md` refuses the commit at each task without a value.
### Delivery

A commit reads the changed cards and the cards their changes link to, so its time no longer grows with the tracker. A problem in a card that arrives without the hooks is reported by `ttrack.py --check`, not by the next commit.
### Notes

A pre-push hook that runs the full check is out of scope.
## Epics
- [EPIC-TTRACK-0010](../all_epics/EPIC-TTRACK-0010.md)
## Depends on
- is blocked by [TASK-TTRACK-0065](TASK-TTRACK-0065.md) Keep comment IDs unique without reading other cards
- is blocked by [TASK-TTRACK-0066](TASK-TTRACK-0066.md) Refuse an epic cycle when a project row moves
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
