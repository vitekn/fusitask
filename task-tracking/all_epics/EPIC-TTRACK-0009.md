# Show epics as a tree in the project card

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | EPIC-TTRACK-0009 |
| FIELD_ASSIGNEE | |

## Description

A project's `## Epics` lists every epic at one level, by ID alone, so it hides the epics' titles and the [parent and child epics](../../docs/technical-specification.md#epic-trees) recorded under `## Linked epics`. Show each epic's title, nest each child under its parent, and read the nesting as the hierarchy:

```markdown
## Epics
- [EPIC-FOO-0001](../../all_epics/EPIC-FOO-0001.md) User accounts
- [EPIC-FOO-0002](../../all_epics/EPIC-FOO-0002.md) Checkout
  - [EPIC-FOO-0003](../../all_epics/EPIC-FOO-0003.md) Payments
    - [EPIC-FOO-0005](../../all_epics/EPIC-FOO-0005.md) Refunds
  - [EPIC-FOO-0004](../../all_epics/EPIC-FOO-0004.md) Delivery options
```

The commit writes the titles and keeps the nesting and `## Linked epics` in step, whichever one is edited. The validator reports a disagreement that is already committed, such as one left by a merge.

### Rules

- A row's parent is the nearest epic row above it in the list nesting, as Markdown renders it. Indent a row where Markdown nests it, at the text of the row above it: two spaces per level under `- ` rows. A row indented otherwise, such as below an unindented note, is an error. Indent notes inside the tree to the level of the rows around them.
- Each epic row ends with the epic's current title. The commit writes it in place of any other text in the row, so a row can be added by ID alone, such as `- EPIC-FOO-0003`.
- Edit the hierarchy in `## Linked epics` of either epic or by moving the row in the project. The commit updates the other places.
- The tree sets the parent of the project's own epics only. Another project's epic can be a parent row, but its own position has no meaning.
- An epic whose parent is not in the list stays at the top level.
- The order of siblings and the notes between rows stay as written. When a row moves, its children move with it.
- Removing a row from the project does not change the epic's parent.
### Delivery sequence

| Task | Scope | Status |
| --- | --- | --- |
| `TASK-TTRACK-0061` | Read the nested epic list and show epic titles | Done |
| `TASK-TTRACK-0062` | Update the project's epic tree when an epic's parent changes | Done |
| `TASK-TTRACK-0063` | Change an epic's parent by moving its row in the project | Done |
| `TASK-TTRACK-0064` | Check the project's epic tree against the epic cards | Done |
| `TASK-TTRACK-0068` | Refuse an epic row whose indentation differs from its nesting | Done |

```mermaid
flowchart LR
    T61["0061 Read the tree"] --> T62["0062 Epic card to project"]
    T61 --> T63["0063 Project to epic cards"]
    T62 --> T64["0064 Agreement check"]
    T63 --> T64
    T61 --> T68["0068 Indentation matches nesting"]
```

Tasks 0062 and 0063 can proceed in parallel. 0064 comes last because the check would refuse ordinary edits until the commit keeps all three places in step. 0068 closes a gap found later: a note could change the nesting without changing any row, so the commit missed the change.
## Linked epics
- has parent [EPIC-TTRACK-0005](EPIC-TTRACK-0005.md) B Commit tracker changes through the Git hooks
## Tasks
- [TASK-TTRACK-0061](../all_tasks/TASK-TTRACK-0061.md) Read the nested epic list and show epic titles
- [TASK-TTRACK-0062](../all_tasks/TASK-TTRACK-0062.md) Update the project's epic tree when an epic's parent changes
- [TASK-TTRACK-0063](../all_tasks/TASK-TTRACK-0063.md) Change an epic's parent by moving its row in the project
- [TASK-TTRACK-0064](../all_tasks/TASK-TTRACK-0064.md) Check the project's epic tree against the epic cards
- [TASK-TTRACK-0068](../all_tasks/TASK-TTRACK-0068.md) Refuse an epic row whose indentation differs from its nesting
## Comments
<!-- ### COMMENT -->
