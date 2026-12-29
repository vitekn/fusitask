# Read and check tracking configuration

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0004 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description
### Implementation

1. Implement `configuration.load_configuration(root)` for the five files under `CONFIG/`. Use the common Markdown reader to locate each designated JSON block and report errors with the file and line.
2. Validate format and block versions, declared field types, defaults, enum ordering, transition map shape, and grant records. Expose the schemas and a `check_field_values(document, schema)` function for snapshot checks. Treat transition and grant evaluation as separate operations on Git changes in later milestones.
### Tests

- Read valid defaults, enum order, and a transition map. Report a missing or duplicate block, an invalid default, and an unknown or missing required field.
### Delivery

Python callers can use the [configuration loader](../../product/git-store/fusitask/src/fusitask/configuration.py) to load typed configuration and check a document against a snapshot schema.
## Epics
- [EPIC-TTRACK-0002](../all_epics/EPIC-TTRACK-0002.md)
## Depends on
- is blocked by [TASK-TTRACK-0003](TASK-TTRACK-0003.md) Parse entity Markdown and retain source ranges
- blocks [TASK-TTRACK-0006](TASK-TTRACK-0006.md) Index canonical entities and relationships in a checkout
## Sprints

### Active
### Completed
- [SPRINT-TTRACK-0001](../all_sprints/SPRINT-TTRACK-0001.md) Foundation sprint [CLOSED]
### Backlog
## Comments
<!-- ### COMMENT -->
