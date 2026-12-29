# Reject a second parent and cycles in epic trees

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0022 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

`EpicEntity._sync_linked_epics` writes reciprocal parent and child rows but checks neither the [one-parent rule nor cycles](../../docs/technical-specification.md#epic-trees).

### Implementation

1. When an edit gives an epic a parent, either through the child's added `has parent` row or the parent's added bare child row, look for a competing parent. A competing parent is another epic whose working `## Linked epics` still lists the child as a bare child row, so moving a child between parents in one change passes in either path order. Raise `ParseError` at the added row.
2. In the same place, walk `has parent` rows upward from the new parent with a visited set through the factory. Raise `ParseError` at the added row if the walk reaches the child.
3. Report a child listed by two parents and a parent cycle across the tracker in `validate_cards`.
4. State the checks in the format guide.
### Tests

- Adding a second parent from the child or from the parent is reported at the added row.
- A link that closes the cycle EPIC-1 → EPIC-2 → EPIC-3 → EPIC-1 is reported.
- Moving a child from one parent to another in one change passes with the old parent before and after the new one in path order.
- `validate_cards` reports a committed cycle and a committed second parent.
## Epics
- [EPIC-TTRACK-0005](../all_epics/EPIC-TTRACK-0005.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
