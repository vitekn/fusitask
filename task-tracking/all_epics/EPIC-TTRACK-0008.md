# Fix the Python code review findings

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | EPIC-TTRACK-0008 |
| FIELD_ASSIGNEE | |

## Description

Fix the 24 findings of the Python code review, made at commit `1e13129`. Each finding has one task. [TASK-TTRACK-0037](../all_tasks/TASK-TTRACK-0037.md) already covered R-04, so it joins this epic and stays in [B](EPIC-TTRACK-0005.md).

### Goals

- A commit never writes wrong, incomplete, or unstable data without an error.
- Every problem is reported with the file and line to fix.
- Git access, shared rules, and entity types each have one definition, and a type check guards the code where entities update each other.
### Delivery sequence

Work from top to bottom. The task numbers follow this order, except for 0037.

| Stage | Task | Finding | Severity | Scope | Blocked by |
| --- | --- | --- | --- | --- | --- |
| 1. Stop wrong data in commits | `TASK-TTRACK-0038` | R-01 | Blocker | Compare cards with history when committing from a linked worktree | - |
| | `TASK-TTRACK-0039` | R-02 | Major | Write linked rows in the same order on every run | - |
| | `TASK-TTRACK-0040` | R-03 | Major | Notice edits to non-ASCII card names in a workflow change | - |
| | `TASK-TTRACK-0037` | R-04 | Major | Keep a sprint's state in agreement with its project list | - |
| 2. Fix the remaining behavior | `TASK-TTRACK-0041` | R-07 | Minor | Reject impossible closure and comment dates | - |
| | `TASK-TTRACK-0042` | R-08 | Minor | Name the file and source line in errors about rewritten comments | - |
| | `TASK-TTRACK-0043` | R-10 | Minor | Report card names that differ only in case | - |
| | `TASK-TTRACK-0044` | R-13 | Minor | Refuse a tracking root outside the repository in every command | 0038 |
| | `TASK-TTRACK-0045` | R-09 | Minor | Supply the default commit message when commit.verbose is set | - |
| | `TASK-TTRACK-0046` | R-11 | Minor | Report broken cards from ttrack.py without options | - |
| 3. Give Git access one owner | `TASK-TTRACK-0047` | R-14 | Minor | Run Git through one module | 0038, 0040 |
| | `TASK-TTRACK-0048` | R-12 | Minor | Report Git failures instead of crashing the checker | 0047 |
| 4. Make the code safe to change | `TASK-TTRACK-0049` | R-24 | Minor | Remove unused code and fix the invalid annotation | - |
| | `TASK-TTRACK-0050` | R-05 | Major | Type-check the links between entities | 0049 |
| | `TASK-TTRACK-0051` | R-18 | Minor | Find headings and code fences with one scanner | - |
| | `TASK-TTRACK-0052` | R-16 | Minor | Detect import cycles that pass through package files | 0051 |
| | `TASK-TTRACK-0053` | R-22 | Minor | Define project codes and placeholder numbers once | - |
| 5. Remove duplication | `TASK-TTRACK-0054` | R-06 | Major | Share the code of parallel fields, lists, and reciprocal links | 0050, 0053 |
| | `TASK-TTRACK-0055` | R-19 | Minor | Choose entity classes from one registry | - |
| | `TASK-TTRACK-0056` | R-23 | Minor | Keep the call stack out of ParseError messages | - |
| 6. Clean up names and speed | `TASK-TTRACK-0057` | R-17 | Minor | Give names shared between modules public names | 0051, 0054 |
| | `TASK-TTRACK-0058` | R-20 | Minor | Move cross-card updates out of the entities and rename their classes | 0054 |
| | `TASK-TTRACK-0059` | R-21 | Minor | Use snake_case for method names | 0054 |
| | `TASK-TTRACK-0060` | R-15 | Minor | Read change markers once per tracker | 0047 |

```mermaid
flowchart LR
    T38["0038 Linked worktrees"] --> T44["0044 Tracking root check"]
    T38 --> T47["0047 One Git module"]
    T40["0040 Workflow change check"] --> T47
    T47 --> T48["0048 Git failures"]
    T49["0049 Unused code"] --> T50["0050 Type check"]
    T51["0051 One scanner"] --> T52["0052 Import cycle test"]
    T50 --> T54["0054 Shared classes"]
    T53["0053 Codes and placeholders"] --> T54
    T51 --> T57["0057 Public names"]
    T54 --> T57
    T54 --> T58["0058 Cross-card updates"]
    T54 --> T59["0059 Method names"]
    T47 --> T60["0060 Change markers"]
```

Tasks 0037, 0039, 0041, 0042, 0043, 0045, 0046, 0055, 0056 have no prerequisites and block nothing, so they can move freely.
### Why this order

- Stage 1 comes first because each of these defects can put wrong data into a commit that passes.
- Stage 2 fixes visible errors with small, independent changes.
- Stage 3 moves the Git calls after their defects are fixed and tested.
- Stage 4 deletes unused code before typing the rest, and adds the type check before larger changes.
- Stage 5 and the moves and renames in stage 6 rely on the type check to find missed callers.
- 0054 starts moving updates of other cards out of the entity classes, and 0058 finishes it.
- 0060 is last because the check takes under half a second on this tracker.
### Rules for every task

- Add a test that fails before the change, unless the task only moves or renames code.
- A task that says behavior stays the same changes no expected result in the existing tests.
- Ship each task on its own. None of them changes the card format, so none needs a code migration.
### Notes

Remarks in the review's pattern and file tables that have no R number are not planned here.
## Linked epics
## Tasks
- [TASK-TTRACK-0038](../all_tasks/TASK-TTRACK-0038.md) Compare cards with history when committing from a linked worktree
- [TASK-TTRACK-0039](../all_tasks/TASK-TTRACK-0039.md) Write linked rows in the same order on every run
- [TASK-TTRACK-0040](../all_tasks/TASK-TTRACK-0040.md) Notice edits to non-ASCII card names in a workflow change
- [TASK-TTRACK-0037](../all_tasks/TASK-TTRACK-0037.md) Keep a sprint's state in agreement with its project list
- [TASK-TTRACK-0041](../all_tasks/TASK-TTRACK-0041.md) Reject impossible closure and comment dates
- [TASK-TTRACK-0042](../all_tasks/TASK-TTRACK-0042.md) Name the file and source line in errors about rewritten comments
- [TASK-TTRACK-0043](../all_tasks/TASK-TTRACK-0043.md) Report card names that differ only in case
- [TASK-TTRACK-0044](../all_tasks/TASK-TTRACK-0044.md) Refuse a tracking root outside the repository in every command
- [TASK-TTRACK-0045](../all_tasks/TASK-TTRACK-0045.md) Supply the default commit message when commit.verbose is set
- [TASK-TTRACK-0046](../all_tasks/TASK-TTRACK-0046.md) Report broken cards from ttrack.py without options
- [TASK-TTRACK-0047](../all_tasks/TASK-TTRACK-0047.md) Run Git through one module
- [TASK-TTRACK-0048](../all_tasks/TASK-TTRACK-0048.md) Report Git failures instead of crashing the checker
- [TASK-TTRACK-0049](../all_tasks/TASK-TTRACK-0049.md) Remove unused code and fix the invalid annotation
- [TASK-TTRACK-0050](../all_tasks/TASK-TTRACK-0050.md) Type-check the links between entities
- [TASK-TTRACK-0051](../all_tasks/TASK-TTRACK-0051.md) Find headings and code fences with one scanner
- [TASK-TTRACK-0052](../all_tasks/TASK-TTRACK-0052.md) Detect import cycles that pass through package files
- [TASK-TTRACK-0053](../all_tasks/TASK-TTRACK-0053.md) Define project codes and placeholder numbers once
- [TASK-TTRACK-0054](../all_tasks/TASK-TTRACK-0054.md) Share the code of parallel fields, lists, and reciprocal links
- [TASK-TTRACK-0055](../all_tasks/TASK-TTRACK-0055.md) Choose entity classes from one registry
- [TASK-TTRACK-0056](../all_tasks/TASK-TTRACK-0056.md) Keep the call stack out of ParseError messages
- [TASK-TTRACK-0057](../all_tasks/TASK-TTRACK-0057.md) Give names shared between modules public names
- [TASK-TTRACK-0058](../all_tasks/TASK-TTRACK-0058.md) Move cross-card updates out of the entities and rename their classes
- [TASK-TTRACK-0059](../all_tasks/TASK-TTRACK-0059.md) Use snake_case for method names
- [TASK-TTRACK-0060](../all_tasks/TASK-TTRACK-0060.md) Read change markers once per tracker
## Comments
<!-- ### COMMENT -->
