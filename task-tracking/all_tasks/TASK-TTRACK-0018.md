# Load the tracker configuration in the v2 model and remove the v1 reader

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0018 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

The v2 card model reads no configuration: task statuses are hard-coded in `base_types._TASK_STATUS_VALUES`, `SprintCard.section_structure`, `TaskEntity`, and `SprintEntity`. The only configuration reader, `configuration.py`, still runs on the v1 `documents.py`, `_model.py`, and `model.json`, and nothing in the v2 model imports it. This task gives the v2 model the [§5 configuration](../../docs/technical-specification.md#5-configuration-and-permissions) and removes the v1 code.

### Implementation

1. Rewrite `ttrack_git/configuration.py` on the v2 primitives. Read each `CONFIG` file with `DocumentText.fromFile`, find its reserved heading (`## Settings` in `repository.md`, `## Schema` in each `*-fields.md`, `## Grants` in `permissions.md`) with `_heading_lines`, and parse its single `json` code block. Raise `ParseError` at the file and line for a missing or repeated heading or block, malformed JSON, a repeated key, an unknown key, and an unsupported version. Keep `RepositorySettings`, `FieldDefinition`, `Grant`, and the current key and value rules, including the legacy `FIELD_STATUS` definition in `task-fields.md`.
2. Read `projects/<CODE>/config.md` when it exists: one `json` block under `## Sprint settings` with `{"version": 1, "taskStatusOrder": [...]}`. Reject an unknown, repeated, or missing workflow value.
3. Declare `configuration` on `EntityFactory` and `project_sprint_order(code) -> tuple[str, ...]`. `ObjectStorage` loads both on first use from its own tracking root, so the historical store in `read_card_pairs` reads the committed configuration and the working store reads the working one.
4. Report a configuration error from `validate_cards` as one diagnostic.
5. Delete `documents.py`, `_model.py`, `model.json`, `_filesystem.py`, `tests/test_documents.py`, and `tests/test_text_patches.py`, and drop `model.json` from the package data in `pyproject.toml`. Move the cases in `tests/test_configuration.py` to the new reader.
### Tests

- The starter and live `CONFIG` files load. Each refusal above is reported at its file and line.
- A project override with an unknown, repeated, or missing status is reported. A project without `config.md` uses the workflow order.
- After a working change to `CONFIG/repository.md`, the historical store still returns the committed workflow.
- `check_task_tracking.py` reports a broken `CONFIG` file, and the live tracker still has 0 diagnostics.
### Delivery

`--compare` and the checker read and check the configuration. No entity uses it yet, so card behavior is unchanged. The v1 reader is gone.
### Notes

- A missing `CONFIG` file, a wrong path case, a case collision, or a symlink raises `ValueError` naming the path.
- `install-hooks.py` now refuses any broken `CONFIG` file, not only `repository.md`.
- `check_field_values` read v1 documents and was removed with them. [TASK-TTRACK-0020](TASK-TTRACK-0020.md) checks custom field values on cards.
## Epics
- [EPIC-TTRACK-0006](../all_epics/EPIC-TTRACK-0006.md)
## Depends on
- blocks [TASK-TTRACK-0019](TASK-TTRACK-0019.md) Order sprint status groups by project and sprint state
- blocks [TASK-TTRACK-0020](TASK-TTRACK-0020.md) Check custom fields and write their creation defaults
- blocks [TASK-TTRACK-0025](TASK-TTRACK-0025.md) Classify changes into logical actions and check grants
- blocks [TASK-TTRACK-0027](TASK-TTRACK-0027.md) Reorganize field rules, sprint groups, and card checks for configured values
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
