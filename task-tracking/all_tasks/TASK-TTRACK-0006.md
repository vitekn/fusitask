# Index canonical entities and relationships in a checkout

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0006 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description
### Implementation

1. Implement `repository.load_repository(tracking_root)` to load configuration, enumerate canonical entity files, parse documents, and index stable IDs and paths. Run `check_field_values` on each entity with a configured schema. The caller supplies the tracking directory. Exclude templates, source, and directory markers from discovery.
2. Check owner, ID/path agreement, duplicate IDs, and typed link targets. Resolve designated relative references against the source file and report missing, mismatched, or out-of-root targets with their source location.
3. Expose lookup by ID, project inventory, incoming edges, and sprint memberships. Keep sprint lists and task backlinks available to the caller and report mismatches without rewriting either file.
### Tests

- Load a tracker both at a checkout root and inside `task-tracking/`. Verify identical incoming dependencies and membership endpoints, including a permitted dependency cycle. Check that a link into the host's source tree is rejected.
### Delivery

Python callers can use `load_repository` to inspect live entities, linked relationships, and both sides of sprint membership. The API reads the working tree.
## Epics
- [EPIC-TTRACK-0003](../all_epics/EPIC-TTRACK-0003.md)
## Depends on
- is blocked by [TASK-TTRACK-0003](TASK-TTRACK-0003.md) Parse entity Markdown and retain source ranges
- is blocked by [TASK-TTRACK-0004](TASK-TTRACK-0004.md) Read and check tracking configuration
- blocks [TASK-TTRACK-0007](TASK-TTRACK-0007.md) Exercise the Python core on our development tracker
- blocks [TASK-TTRACK-0008](TASK-TTRACK-0008.md) Resolve prerequisites written as task titles
## Sprints

### Active
### Completed
- [SPRINT-TTRACK-0001](../all_sprints/SPRINT-TTRACK-0001.md) Foundation sprint [CLOSED]
### Backlog
## Comments
<!-- ### COMMENT -->
