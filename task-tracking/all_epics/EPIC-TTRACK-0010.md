# Check only the changed cards on commit

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | EPIC-TTRACK-0010 |
| FIELD_ASSIGNEE | |

## Description

The pre-commit hook applies the changed cards one at a time, writing the cards each change links to, and then runs `validate_cards`, which reads every card in the tracker. At 9,000 cards that check takes 13 seconds per commit, and its time grows with the tracker.

The commit itself enforces nearly every rule `validate_cards` checks for the cards it writes. Draft placement refuses file names that differ only in case, `write()` runs each card's `check()`, and the link handlers refuse missing targets, second parents and cycles. Two gaps remain: a comment record copied from another card keeps its ID, and moving a project row can close an epic cycle through another project's epics. Close both gaps, then check only the changed cards on commit, and keep the full check as a command for cards that arrive without the hooks.

### Delivery sequence

| Task | Scope | Status |
| --- | --- | --- |
| `TASK-TTRACK-0065` | Keep comment IDs unique without reading other cards | Done |
| `TASK-TTRACK-0066` | Refuse an epic cycle when a project row moves | Done |
| `TASK-TTRACK-0067` | Check only the changed cards on commit | Done |

```mermaid
flowchart LR
    T65["0065 Comment IDs"] --> T67["0067 Changed cards only"]
    T66["0066 Cycle on row move"] --> T67
```

Tasks 0065 and 0066 can proceed in parallel. 0067 comes last because, without them, dropping the full check would let a duplicate comment ID or an epic cycle into a commit.
## Linked epics
- has parent [EPIC-TTRACK-0005](EPIC-TTRACK-0005.md) B Commit tracker changes through the Git hooks
## Tasks
- [TASK-TTRACK-0065](../all_tasks/TASK-TTRACK-0065.md) Keep comment IDs unique without reading other cards
- [TASK-TTRACK-0066](../all_tasks/TASK-TTRACK-0066.md) Refuse an epic cycle when a project row moves
- [TASK-TTRACK-0067](../all_tasks/TASK-TTRACK-0067.md) Check only the changed cards on commit
## Comments
<!-- ### COMMENT -->
