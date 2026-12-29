# Detect import cycles that pass through package files

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0052 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Finding R-16 (minor) of the code review.

`configuration.py` and `model/base/entities_base.py` imported from each other's packages. This worked only while `model/base/__init__.py` was empty. [TASK-TTRACK-0051](TASK-TTRACK-0051.md) removed the import from `configuration.py`, so `entities_base.py` can keep its ordinary import of `Configuration`.

`tests/test_imports.py` did not report that risk. Importing `model.base.sections_base` also runs `model/base/__init__.py`, but `import_graph()` records only `sections_base`. A cycle through an `__init__.py` file can therefore pass the test and still make an import fail.

### Implementation

1. In `import_graph()`, also record the packages that contain the imported module, because Python runs their `__init__.py` files first. Leave out the packages that contain the importing module, which are already being imported.
### Tests

- In a temporary `ttrack_git` package, `settings.py` imports `model/base/leaf.py`, `model/base/__init__.py` imports `model/base/entity.py`, and `entity.py` imports `settings.py`. The graph has a cycle. With an empty `model/base/__init__.py`, it has none.
- The existing test finds no cycle in the current code.
### Delivery

The import test fails when a re-export in an `__init__.py` file creates a cycle. Only the test changes.
## Epics
- [EPIC-TTRACK-0008](../all_epics/EPIC-TTRACK-0008.md)
## Depends on
- is blocked by [TASK-TTRACK-0051](TASK-TTRACK-0051.md) Find headings and code fences with one scanner
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
