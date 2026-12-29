# Keep entity IDs relative and resolve paths in the factory

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0013 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Keep `EntityId.path` relative to the tracking root for lookup IDs, loaded entities, and link labels. An ID and its filename identify the same card in either store. The factory supplies the root for the working or historical checkout and resolves the full path for file I/O. Markdown destinations remain relative to the document that holds the link.

The two stores introduced by [TASK-TTRACK-0012](TASK-TTRACK-0012.md) currently resolve paths by rewriting a copy of the ID. Link construction also prefixes the source root onto its label. Each increment below moves a caller to the factory before the old path handling is removed.

### Implementation

1. **Resolve document paths through the factory.** Keep the ID copy in `ObjectStorage.get_object` through step 1 so existing link callers still receive the paths they expect.

   - **1.I — Add the factory resolver.** Declare `tracking_root: Path | None` and `resolve_file_path(id: EntityId) -> Path` on `EntityFactory`. Implement the method in `ObjectStorage` by joining its root, `id.path`, and `id.filename`. With no root, keep using `id.path / id.filename`. Verify that two rooted stores resolve one relative task ID to different files, leave the input ID intact, and accept the already-rooted ID used during migration.
   - **1.II — Resolve a task ID in its checkout.** Keep `entity_id: EntityId` in `Document.__init__`. Pass the factory from `TaskCard` so the document resolves the ID through `factory.resolve_file_path(entity_id)`. Callers that supply only the ID and structure use the existing `_file_path` method. Verify both constructor forms and the different document paths and assignees in `read_card_pairs`.
   - **1.III — Migrate the other cards that already receive a factory.** Switch `EpicCard`, `SprintCard`, and `UserCard` one constructor at a time to `factory.resolve_file_path(id)`. For each, use its existing constructor test with a relative ID and a rooted store. Check the parsed heading and exact file path, including the user filename's case.
   - **1.IV — Pass the factory to the project card.** Change `ProjectEntity` to construct `ProjectCard(id, factory)` and use the resolver in that card. Update its direct constructor test and verify that `ProjectId("FOO")` opens `projects/FOO/readme.md` under the supplied root.
   - **1.V — Resolve the three sprint-list files.** In `_SprintList.__init__`, accept a matching `SprintListId` directly or derive one with `SprintListId.fromProject(project_id, kind)` using the stem of `list_filename`. Resolve the list ID through the factory. Preserve the existing rootless call with an already-rooted project ID and the existing error for a mismatched list kind. Test both ID forms against `active.md`, `backlog.md`, and `completed.md`. Remove both `_file_path` methods once all callers use the resolver.

     With `ActiveSprintList(project_id, ObjectStorage())`, the project ID can carry an absolute directory such as `/tmp/tracker/projects/FOO`. `SprintListId.fromProject()` produces the relative directory `projects/FOO/sprints`, which a rootless store would read from the process's working directory. When `factory.tracking_root is None`, setting `list_id.path = id.path / "sprints"` preserves the checkout supplied by the caller. A rooted factory supplies the checkout itself.

2. **Use relative IDs at the call sites.** Give the default path in `list_entity_ids.py` a rooted store and pass IDs directly. In the assignee helper and `EntityLink`, pass the canonical user or target ID to the factory without rebasing its directory. In `links_base.py`, use the factory's root to interpret Markdown destinations and the resolved target file to render `EntityLink.relative_path` from the directory containing the link. Pass that source directory explicitly when building links from IDs, including task links created for sprint cards. Remove `_tracking_root` once the last caller uses the factory. Verify that nested project sprint lists and user profile links render the same relative destinations in both checkouts.
3. **Enforce the relative-ID contract.** Require a root when creating `ObjectStorage`. Remove the `factory.tracking_root is None` branch from `_SprintList.__init__` and the ID copy and path rewrite from `get_object`. Validate that an ID's path is tracker-relative and cannot escape the root before returning a cached entity or opening a file. Update direct constructor tests to use a rooted factory. Verify that the lookup ID, loaded entity ID, and link label all keep their relative paths throughout reads and writes.
### Acceptance

- Load the same ID through working and historical stores. Assert equal IDs and different absolute `Document.file_path` values. Following a link returns the cached target from the same store as its source.
- Render links across top-level entity folders and from a nested project sprint list. Assert the exact file-relative destination, including filename case and percent encoding where applicable.
- In a temporary tracker, reject absolute and escaping lookup paths, including on a cache hit. Exercise writes, including `--compare`, on the temporary tracker.
## Epics
- [EPIC-TTRACK-0004](../all_epics/EPIC-TTRACK-0004.md)
## Depends on
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
