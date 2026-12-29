# Publish onto the current shared branch

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | EPIC-TTRACK-0012 |
| FIELD_ASSIGNEE | |

## Description

`git publish` commits and pushes, but it never takes in what others published. When the shared branch has moved, the push is rejected and the user runs `git pull --rebase` and `git push` by hand. Running `git publish` again fails, because there is nothing new to commit. Git also replays commits without the `pre-commit` hook, so a badly resolved conflict can leave a link in only one of its two cards.

Make `git publish` bring the branch up to date first, check only what it publishes, and work again after any interruption.

### Publish flow after this epic

```mermaid
flowchart TD
    publish["git publish"] --> fetch["Fetch origin"]
    fetch --> moved{"Has origin's branch moved?"}
    moved -- yes --> renumber["Renumber unpublished cards whose number is taken"]
    renumber --> rebase["Rebase, with uncommitted edits set aside"]
    rebase --> recommit["Commit each unpublished commit again through the hook"]
    recommit --> commit
    moved -- no --> commit["Commit the edits through the hook, if there are any"]
    commit --> push["Push"]
```
### Contracts

- Publishing never runs the full `ttrack.py --check`. The `pre-commit` hook checks each commit against its parent, as for any commit, so the time depends on the unpublished changes and not on the size of the tracker. `ttrack.py --check` stays a manual command, for commits made without the hooks or a rebase run by hand.
- The hook's comparison keeps `HEAD` as its base. Comparing several unpublished commits with `origin` at once would refuse valid work, such as two status changes that `transitions` allows only one after the other.
- Uncommitted edits are committed after the update, so a draft gets a number that no published card has. They are committed first when a card is renumbered, or when there are both unpublished commits and new tracker files.
- `origin/<branch>` is the remote branch with the name of the current branch, as `git push origin HEAD` uses today. Publishing never force-pushes.
- The card published first keeps its number. The unpublished tasks, epics, and sprints take the next free ones.
- A stop leaves the edits and commits recoverable and names the files to fix. After that, `git publish` finishes the work. A merge or rebase that the user started stays theirs to finish.
### Delivery sequence

| Task | Scope | Status |
| --- | --- | --- |
| `TASK-TTRACK-0077` | Run `git publish` from `ttrack.py` and push commits that a rejected push left behind | Done |
| `TASK-TTRACK-0078` | Take in published changes before committing the edits | Done |
| `TASK-TTRACK-0079` | Replay unpublished commits through the hook | Done |
| `TASK-TTRACK-0081` | Continue a stopped `git publish` by running it again | Done |
| `TASK-TTRACK-0080` | Renumber unpublished cards whose number is taken | Done |
| `TASK-TTRACK-0082` | Update an old `git publish` command from the hook | Done |

```mermaid
flowchart LR
    T77["0077 Publish command"] --> T78["0078 Update before the commit"]
    T78 --> T79["0079 Replay through the hook"]
    T79 --> T81["0081 Continue a stop"]
    T79 --> T80["0080 Renumber taken IDs"]
    T77 --> T82["0082 Update old clones"]
```

0078 extends the command 0077 adds, 0079 extends the rebase 0078 adds, 0081 finishes the stops of 0078 and 0079, 0080 relies on 0079's replay to add the project rows again, and 0082 brings 0077's command to clones that only pull.
### Notes

This covers `git publish` only. The `pre-rebase` and `pre-push` hooks and the recovery refs stay in [milestone E](../../docs/technical-specification.md#11-incremental-implementation-and-integration).
## Linked epics
## Tasks
- [TASK-TTRACK-0077](../all_tasks/TASK-TTRACK-0077.md) Run git publish from ttrack.py and make it repeatable
- [TASK-TTRACK-0078](../all_tasks/TASK-TTRACK-0078.md) Take in published changes before git publish commits
- [TASK-TTRACK-0079](../all_tasks/TASK-TTRACK-0079.md) Replay unpublished commits through the hook
- [TASK-TTRACK-0081](../all_tasks/TASK-TTRACK-0081.md) Continue a stopped git publish by running it again
- [TASK-TTRACK-0080](../all_tasks/TASK-TTRACK-0080.md) Renumber unpublished cards whose number is taken
- [TASK-TTRACK-0082](../all_tasks/TASK-TTRACK-0082.md) Update an old git publish command from the hook
## Comments
<!-- ### COMMENT -->
