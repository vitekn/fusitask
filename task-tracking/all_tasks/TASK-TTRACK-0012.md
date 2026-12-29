# Report field and link changes from two versions of a card

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0012 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Report changes to individual source fields and whole ordered link sections. For example, deleting Ana's assignee row must report the old field and an absent new row even though `TaskEntity` reconstructs an empty assignee. A later assignment handler can use that report to update Ana's user card.

**Implementation steps**

1. **Read both versions.** Give each `ObjectStorage` its own tracking root. The working store reads the contributor's checkout. The old store reads a temporary detached Git worktree at the commit being compared. Each store uses the existing entity → card → `DocumentText.fromFile()` path and keeps its own cache.

   **Changes, in implementation order**

   1. In `object_storage.py`, add an optional `tracking_root` to `ObjectStorage`. In rooted mode, `get_object(id)` accepts a tracker-relative ID. On a cache miss, make a store-local copy of the ID and set its directory to `tracking_root / id.path` before calling the existing entity constructor. Preserve the filename, including case for user IDs. The caller can pass the same ID to both stores. Existing `ObjectStorage()` callers can still supply an already resolved ID.
   2. Add `read_card_pairs(tracking_root: Path)` in `ttrack_git/card_changes.py`. Inside the function, pin `HEAD` once. Discover affected paths with `git diff --name-status --no-renames -z <commit>` and untracked paths with `git ls-files --others --exclude-standard -z`, scoped to the tracker. Include the five existing card locations and the active, backlog, and completed project sprint-list files. Use tracker-relative paths for `create_id_from_path()`. For an unborn branch, only the working side has cards.
   3. Treat each affected path discovered in step 2 as an independent **root card**. If a committed card is missing from its original path, report that path and reject the comparison before yielding pairs. This also catches a rename reported as a deletion and an addition. See the [phase 1 card path rule](../../docs/technical-specification.md#4-storage-and-document-grammar).

      | Root card | Old store | Working store |
      | --- | --- | --- |
      | Edited | Read committed card | Read working card |
      | Added or untracked, including before the first commit | `None` | Read working card |

      Create one detached worktree with `git worktree add --detach <temp> <commit>` on the first old-store read and reuse it for later roots. Use the same repository-relative tracking prefix in both stores, such as `<temp>/task-tracking` and `<checkout>/task-tracking`. A clean Git worktree gives historical rows their original line numbers and empty change markers.

      Compare the link rows stored in the root. The report can read their target IDs, roles, and assignees directly from the parsed links, so it never calls `get_target()`. A later handler that needs data from a linked card may open that direct target in the working store and stop there. Only independent discovery as a root triggers a historical read of that target. For example, given A → B → C, editing A and B yields one pair for A and one for B. C stays unopened by the report.
   4. Have `read_card_pairs(...)` yield `(entity_id, old_entity, working_entity)` in path order, with a working entity for every root. Use `None` for the old entity of a new card. Surface Git or parse failures with the side and tracker-relative path. In `list_entity_ids.py --compare`, import `read_card_pairs` from `ttrack_git.card_changes`, pass the tracking root, and print each returned ID and which versions loaded. Step 2 consumes each entity's `.document`. Keep the old checkout available until the pairs have been consumed, then run `git worktree remove <temp>` on success or error. Comparing uses no entity writers. `--compare` then writes each card after comparing it, as [TASK-TTRACK-0014](TASK-TTRACK-0014.md) describes.

   ```mermaid
   flowchart TD
       cli["list_entity_ids.py --compare"] --> pair["ttrack_git.card_changes.read_card_pairs(tracking_root)"]
       head["Pinned HEAD → temporary detached worktree"] --> old["ObjectStorage(old tracking root)"]
       checkout["Contributor's checkout"] --> working["ObjectStorage(working tracking root)"]
       pair --> old
       pair --> working
       old --> oldCard["Entity → Card → fromFile(old path)"]
       working --> newCard["Entity → Card → fromFile(working path)"]
       oldCard --> result["ID, old entity or None, working entity"]
       newCard --> result
       result --> next["Step 2 · index each card's parsed items"]
   ```

   **Verify Step 1.** Commit a task assigned to Ana, stage Ben, and change the working file to Cara. Load the same relative ID through both stores. Expect Ana with a clean source row and Cara with a changed row. Check that the input ID remains relative and that repeated lookups reuse the entity in each store. Cover an untracked card and an embedded project sprint-list card. Verify that deleting or renaming a committed card reports its original path and yields no pairs. With A → B → C, edit A alone and verify only A opens on each side. Then edit B as well and verify A and B each open once per side. Verify that success and a malformed-card error both clean up the temporary worktree and preserve the contributor's files and index.

2. **Index the parsed items.** In `ttrack_git.card_changes`, implement `index_card_items(pairs)` to build the old and working dictionaries from the pairs. Have the comparison mode in `list_entity_ids.py` pass the result of `read_card_pairs(tracking_root)` to this function. Key it by the typed `EntityId` from the path and the full declared section path. Store `FieldSection.parsed_fields` by normalized field name. Store a link section's existing `parsed_tasks`, `parsed_epics`, or `parsed_sprints` as one ordered list. For example, `new[task_id]["Fields"]["FIELD_ASSIGNEE"]` is one field and `old[sprint_id]["Tasks/TODO"]["links"]` is the whole list. Keep present empty rows and lists. When indexing sections, distinguish a source heading from the empty placeholder that `create_sections` supplies for an omitted heading.
3. **Compare and log the proposed calls.** Walk the union of keys from both sides. Log one call per changed field or whole link section with the owning entity, section path, and old/new arguments. Use `None` on the missing side. Cover removal (+/−), addition (−/+), and modification (+/M). Equal items produce no call. Compare parsed field values and each link's original row text in list order, independently of source line numbers. A title, path spelling, or Markdown formatting edit triggers the section callback even when the target ID is identical. The observer decides what the edit means. Run comparison even when `has_changes()` is false on every surviving row.
4. **Extract the observer.** Give the observer two methods, `on_field_changed(old, new, context)` and `on_links_changed(old, new, context)`. Context identifies the working entity and section path. Move step 3's logging into a logging observer. Pass that observer to the same comparison function and verify the same calls, arguments, and order. The report itself writes nothing. It runs before write-time normalization, which `--compare` applies afterward.
5. **Report one field type at a time.** Start with `AssigneeField`. Have the observer construct it from each present parsed `Field` and report the old/new user IDs, distinguishing a removed row from an empty field. Next cover `TaskStatusField`, then `SprintStateField`. Repeat the same small step for project short name, each concrete card ID field, and each sprint schedule field. Dispatch by field name and owning card type where names are shared. Keep the generic report for other parsed fields. Test each type as it is added.
6. **Report one link type at a time.** Start with plain `EpicLink` in a user's Epics section. Match by `label` to report added and removed IDs and order changes. Repeat for `TaskLink`, then `SprintLink`. Add `TaskRelationshipLink`, then `EpicRelationshipLink`, reporting a changed `how` for the same target. Add `InSprintTaskLink` last and report changes to its assignee. Keep one callback per changed section and inspect its old/new lists inside the observer. Use only parsed source data throughout. A project's generated `SprintListLink` is outside the source inventory.

**Acceptance**

- In a temporary Git tracker, delete Ana's assignee row, clear it, and replace Ana with Ben in separate runs. Assert the exact old/new field arguments. For each entity that reconstructs fields, verify generated field rows report `has_changes()` and stay out of the parsed field inventory.
- Delete the middle of three links, then test a reorder separately. Assert one section callback in each case, the removed link's original line number, and the order of both lists. At a stable target ID, edit the role, assignee, title, path spelling, and formatting separately. Each edit produces one callback with the original rows and the same membership.
- Compare identical snapshots and expect no callbacks. Run `--compare` twice on a temporary copy of the development tracker and verify that the second run changes no file.

## Epics
- [EPIC-TTRACK-0004](../all_epics/EPIC-TTRACK-0004.md)
## Depends on
## Sprints

### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
