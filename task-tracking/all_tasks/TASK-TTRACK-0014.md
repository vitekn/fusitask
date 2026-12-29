# Reconcile the v2 model and development driver with the specification

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0014 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

This task compares `list_entity_ids.py` and the [`ttrack_git.model`](../../product/git-store/fusitask/src/fusitask/model) package at commit `676ec3d` with the [technical specification](../../docs/technical-specification.md). Each finding was confirmed in the code, in temporary Git repositories, or by loading `task-tracking/` read-only.

**Decision (2026-12-11):** where v1 and v2 differ, v2 is correct. The specification, shipped documents, validator, and tests follow v2. Defects in v2 are still fixed in code.

Status values compare the implementation with the current specification text:

- **Matches**: the implementation follows the specification.
- **Partial**: some of the specified behavior is implemented.
- **Diverges**: the implementation contradicts the specification.
- **Missing**: not built yet.
- **Beyond spec**: implemented, but the specification does not cover it.

Resolution values:

- **Spec follows v2**: update the specification and shipped documents (steps 10–11).
- **Fix v2 (step N)**: change the code.
- **Port (step N)**: move the v1 code still in use to v2.
- **Milestone X**: built with that milestone in [§11](../../docs/technical-specification.md#11-incremental-implementation-and-integration).

### Driver commands

| Command | Behavior | Specification | Resolution |
| --- | --- | --- | --- |
| No argument | Loads every task, epic, sprint, user, and project card and calls `write()` on each one. Project sprint lists are skipped. The first load error stops the run, and the failure count is always 0. | Development driver only. | Keep |
| `--compare` | Takes one changed card at a time and compares it with `HEAD`. Logs field and link changes and runs the entity handlers. Writes the card and every card the handlers loaded, then rereads the next card from disk. Rejects a deleted or renamed committed card. | **Diverges.** [§6](../../docs/technical-specification.md#6-file-changes-and-saves) and [§9](../../docs/technical-specification.md#9-native-git-and-client-hooks) give this job to the `pre-commit` hook, which validates the whole candidate before writing anything. [TASK-TTRACK-0012](TASK-TTRACK-0012.md) and [TASK-TTRACK-0013](TASK-TTRACK-0013.md) describe a read-only report. | Spec follows v2. Fix v2 (step 5) |
| `--place-files` | Assigns IDs and canonical filenames to untracked epic, task, and sprint drafts. | **Matches** the draft placement rules in [§4](../../docs/technical-specification.md#4-storage-and-document-grammar). | Keep |
| `--create-project CODE` | Writes `projects/CODE/readme.md`, the three sprint lists, and the backlog sprint `SPRINT-CODE-0001`. If a write fails, removes the files already created. | **Beyond spec.** [§3](../../docs/technical-specification.md#starter-checkout) creates projects from templates. The specification does not define `FIELD_SHORTNAME`. | Spec follows v2 |
### Comparison with the specification

| Area | Specification | Implementation | Status | Resolution |
| --- | --- | --- | --- | --- |
| Module layout ([§2](../../docs/technical-specification.md#2-runtime-architecture)) | `documents.py`, `repository.py`, `validate.py`, `normalize.py`, `git.py`, and `hooks.py` | The v2 `model/` package and `card_changes.py` back the driver. The v1 modules `documents.py`, `repository.py`, `configuration.py`, and `normalize.py` back `check_task_tracking.py` and `test_live_tracker.py`. v2 imports `_resolve_path` from v1 `repository.py`. | Diverges | Spec follows v2. Port (step 6) |
| Live tracker | One validator accepts the canonical data. | v2 loads every live card. The v1 validator reports 116 diagnostics on the same files, mostly about how v2 writes field rows. Both live-tracker tests fail. v2 does not read the unlinked legacy sprint `projects/TTRACK/sprints/backlog/thebacklog.md`. | Diverges | Port (step 6). Fix v2 (step 7) |
| JSON model ([§4](../../docs/technical-specification.md#4-storage-and-document-grammar)) | `model2.json` declares the document structure, and its items name Python normalizer classes. | Cards hard-code their `section_structure`. Each entity's `on_field_changed` and `on_links_changed` handlers do the normalization. | Diverges | Spec follows v2 |
| Field rows (§4) | One `{FIELD_NAME}: {VALUE}` row per line after a blank line. Reject duplicate, unconfigured, and multi-line rows. | Writes `{FIELD_NAME}:{value}` without the blank line. Duplicate rows collapse to the last one. The task, sprint, and project writers drop every row they do not model. | Diverges | Spelling: spec follows v2. Duplicate and dropped rows: fix v2 (step 2) |
| Project fields (§4) | `FIELD_ID`, plus one `FIELD_ASSIGNEE` that names a user profile | Requires `FIELD_SHORTNAME` and raises `KeyError` when it is missing. Has no assignee member, so `write()` drops `FIELD_ASSIGNEE`. | Diverges | `FIELD_SHORTNAME`: spec follows v2. Assignee and error: fix v2 (step 1) |
| Reserved sections (§4) | Sections in canonical order. Headings inside code fences are content. | Cards declare the specified order. A `## Depends on` example in a fenced block in the description is parsed as the real section and fails to load. Custom headings move under `## Description`. | Partial | Fences: fix v2 (step 3). Custom headings: spec follows v2 |
| Task statuses and groups ([§5](../../docs/technical-specification.md#5-configuration-and-permissions)) | Status values come from `taskWorkflow`, and each project's `config.md` can set the group order. | `TaskStatus` and `SprintCard` hard-code `TODO`, `IN_PROGRESS`, and `DONE`. Nothing reads `CONFIG/`. | Missing | Milestone B |
| Task-to-task links ([§7](../../docs/technical-specification.md#task-to-task-links)) | Rows use the roles `prerequisite`, `duplicate`, `clone`, and `related`, with a reciprocal row on the target. Only a prerequisite may link to its own task. | Reciprocal rows, one-sided-change conflict reports, and the self-link rule work. The parser accepts the specified role words, but the writer emits `is blocked by`, `blocks`, `duplicates`, `clones`, and `relates to`. | Partial | Spec follows v2 |
| Epic trees ([§7](../../docs/technical-specification.md#epic-trees)) | A parent lists each child as a bare link, and the child has a `has parent` backlink. Reject self-links, cycles, and multiple parents. | Reciprocal rows work and self-links are rejected. Nothing checks for cycles or multiple parents. | Partial | Milestone B |
| Sprint membership ([§7](../../docs/technical-specification.md#sprint-membership)) | An edit at either endpoint propagates to the other. | Editing a sprint's `## Tasks` updates the task's status and backlinks. Editing a task's `## Sprints` has no effect. | Partial | Milestone B |
| Active and backlog sprints ([§7](../../docs/technical-specification.md#active-and-backlog-sprint-normalization)) | Adding a task to an active sprint removes it from every backlog sprint. Active sprint groups follow task status. | Running sprints regroup by status, and backlog and completed lists stay as written. `SprintEntity` edits the card's parsed source lists in place, so the comparison input changes during the run. `test_task_status_appends_moved_rows_in_each_active_sprint` fails for this reason. There is no backlog removal. | Partial | Parsed lists: fix v2 (step 4). Backlog removal: milestone B |
| Sprint lifecycle ([§8](../../docs/technical-specification.md#close-and-reopen-a-sprint)) | Moving a sprint between lists changes its state. Activation, closure, and reopening set the schedule. The closure snapshot is found in Git history. | State changes, backlink moves, schedule defaults, and `FIELD_CLOSED_AT` work. Closure transitions cannot be looked up in Git history. | Partial | Milestone G |
| User profiles ([§4](../../docs/technical-specification.md#user-profiles)) | `## Fields`, `## Epics`, and `## Tasks` sections | Changing a task or epic assignee updates the profile's `## Tasks` or `## Epics` list as a backlink. | Beyond spec | Spec follows v2 |
| Comments ([§4](../../docs/technical-specification.md#comments)) | `COMMENT-<UUID>` records whose author and creation time cannot change | `## Comments` is kept as raw text. The comment field types exist, but no card uses them. v1 `documents.py` parses comment records. | Missing | Port (step 8) |
| Draft input ([§6](../../docs/technical-specification.md#draft-input-validation-and-normalization)) | Date shorthand, derivable fields, and references by ID or title | A task's missing ID, status, and assignee are filled in. A bare ID becomes a canonical link. Date shorthand and title lookup are not implemented. | Partial | Milestone A.1 |
| Write strategy (§6) | Plan the edits, validate the whole candidate, then apply focused patches that preserve unrelated bytes. Running it again changes nothing. | Re-renders every written card in full. An error leaves earlier cards written. A second `--compare` before committing fails after a status change or a prerequisite edit, because the rows the first run wrote differ from `HEAD`. | Diverges | Whole-card rendering and per-card writes: spec follows v2. Rerun: fix v2 (step 5) |
| Implemented as specified | | Canonical card paths and IDs; rejecting deleted or renamed committed cards; sprint assignee markers; epic membership at both endpoints; reporting a missing user profile; checking IDs against the committed version | Matches | Keep |
| Configuration, permissions, and hooks ([§5](../../docs/technical-specification.md#5-configuration-and-permissions), [§9](../../docs/technical-specification.md#9-native-git-and-client-hooks)) | | Not in v2. The driver is the only entry point. | Missing | Milestone B |
### Implementation

Fix v2:

1. In `ProjectEntity`, add `field_assignee` and write it after `FIELD_SHORTNAME`. Raise `ParseError` instead of `KeyError` when `FIELD_SHORTNAME` is missing.
2. In the entity constructors, raise `ParseError` at a duplicate field row. In each `write()`, keep field rows the entity does not model.
3. In `extract_unknown_sections()` and `create_sections()`, treat headings inside fenced code blocks as content.
4. In `SprintEntity.__init__`, copy the three task lists so regrouping leaves the parsed source rows intact.
5. Make a second `--compare` run before committing succeed. In `SprintEntity.move_task_to_status`, leave a row already in its target group in place. In `TaskEntity._sync_linked_tasks`, accept a reciprocal row that already has the inverse role. Do not report either as a conflicting edit.

Port and remove v1:

6. Move `_resolve_path` from `repository.py` into the v2 link base, `model/base/links_base.py`. Port `check_task_tracking.py` and `test_live_tracker.py` to `ObjectStorage`. Delete `repository.py`, `normalize.py`, `test_repository.py`, and `test_normalize.py`. `documents.py`, `configuration.py`, `_filesystem.py`, and `_model.py` hold the `CONFIG/` contract, so keep them until v2 reads configuration in milestone B. Keep `_utc.py`, which v2 uses.
7. Delete `projects/TTRACK/sprints/backlog/thebacklog.md`. Its sprint `TTRACK-THEBACKLOG` has no tasks, and nothing links to it.
8. Port comment records from v1 `documents.py` to a v2 comments section in `TaskCard`. Use the existing `CommentAuthorField` and `CommentCreatedAtField`.
9. Update the seven stale tests in `test_model_types.py` to the v2 `DocumentText` and ID APIs, empty assignees, and custom headings moving under `## Description`.

Make the specification and documents follow v2:

10. In `technical-specification.md`:
    - §2: the module layout of `model/`, `card_changes.py`, and `change_observer.py`.
    - §4: field rows written as `{FIELD_NAME}:{value}` with no blank line.
    - §4: relationship rows written as `is blocked by`, `blocks`, `duplicates`, `is duplicated by`, `clones`, `is cloned by`, or `relates to`. The parser still accepts the role words listed today.
    - §4: custom headings move under `## Description`.
    - §4: projects use `FIELD_SHORTNAME`, and a profile's `## Epics` and `## Tasks` mirror its assignments.
    - §4: entity change handlers normalize in place of JSON normalizer references.
    - §6 and §9: whole cards are rendered and written one at a time, and a rerun must succeed.
11. Update the starter templates, `docs/format.md`, and the `task-tracker` skill from the v1 layout:
    - task sections `## Duplicates`, `## Clones`, and `## Relates to`;
    - epic `## Epics`;
    - the sprint marker `[Ana_Silva]`;
    - `FIELD_SNAPSHOT_REV`.

    Also update `architecture.md`, the TTRACK project's "Exercise the Python core" section, and Tasks 12 and 13, which describe `--compare` as read-only. Make the scheduling exercise in `test_live_tracker.py` fill the updated templates instead of calling `create_project`.
### Acceptance

- A project card keeps `FIELD_ASSIGNEE` when it is written.
- A duplicate field row is reported at its source line.
- A fenced `## Depends on` example creates no relationship.
- In a temporary repository, after a status change and a prerequisite edit, a second `--compare` before committing succeeds and changes no file.
- The v2 `check_task_tracking.py` reports no diagnostics on `task-tracking/`.
- `test_card_changes.py`, `test_model_types.py`, and `test_live_tracker.py` pass.
- Comment records load with their author and creation time.

Rows resolved as milestones stay out of this task.
## Epics
- [EPIC-TTRACK-0004](../all_epics/EPIC-TTRACK-0004.md)
## Depends on
## Sprints

### Active
- [SPRINT-TTRACK-0002](../all_sprints/SPRINT-TTRACK-0002.md) The first sprint [RUNNING]
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
