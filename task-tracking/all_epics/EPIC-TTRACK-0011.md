# End-to-end tests of the shipped product

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | EPIC-TTRACK-0011 |
| FIELD_ASSIGNEE | |

## Description

Test the product the way a team meets it: ship it with `product/ship_product.py`, create the repository, install the hooks, then create and change cards by copying templates and running `git publish`, using only the shipped guides and the hook output. Each scenario is first run by hand, then kept as an automated test. A test fails with a report when a step's result differs from what the guides and the previous output lead the user to expect, such as a message that does not say how to fix the card.

### Contracts

- The suite lives in `e2e/`, outside the unit tests, and runs with `python -m unittest discover -s e2e`. It needs Git, Python 3.10, and `markdown-it-py`.
- Each scenario works in a fresh shipped repository with a local bare `origin`, so `git publish` commits and pushes. The harness sets the Git identity and `ttrack.account` in each repository and ignores the host's Git configuration, so a run on a CI runner or a developer machine behaves the same.
- Each test writes `<test id>.md` to the directory in `TTRACK_E2E_REPORTS`, or a temporary one: for each step, its purpose, command, exit status, output, and the files the commit changed. A failing test names its report and the step that failed.
- A scenario step that edits a card does what the hook output or the guide says, as a user would, and records the message it acted on.
### Delivery sequence

| Task | Scope | Status |
| --- | --- | --- |
| `TASK-TTRACK-0069` | Ship a tracker and report each step | Done |
| `TASK-TTRACK-0070` | Create each kind of card from its template | Done |
| `TASK-TTRACK-0071` | Link tasks, epics, assignees, and sprints | Done |
| `TASK-TTRACK-0072` | Build and change epic trees | Done |
| `TASK-TTRACK-0073` | Write, copy, and refuse comment changes | Done |
| `TASK-TTRACK-0074` | Change several cards in one publish | Done |
| `TASK-TTRACK-0075` | Run the end-to-end suite in Docker | Done |
| `TASK-TTRACK-0076` | Run the end-to-end suite in GitHub Actions | Done |

```mermaid
flowchart LR
    T69["0069 Harness and reports"] --> T70["0070 Create cards"]
    T69 --> T75["0075 Docker"]
    T75 --> T76["0076 GitHub Actions"]
    T70 --> T71["0071 Links and sprints"]
    T70 --> T72["0072 Epic trees"]
    T70 --> T73["0073 Comments"]
    T70 --> T74["0074 Several cards at once"]
```

0071 to 0074 use the cards 0070's `seed()` creates and can proceed in parallel. 0075 needs only the harness. 0076 runs 0075's image, and the workflow runs every scenario added after it.
## Linked epics
## Tasks
- [TASK-TTRACK-0069](../all_tasks/TASK-TTRACK-0069.md) Ship a tracker and report each step
- [TASK-TTRACK-0070](../all_tasks/TASK-TTRACK-0070.md) Create each kind of card from its template
- [TASK-TTRACK-0071](../all_tasks/TASK-TTRACK-0071.md) Link tasks, epics, assignees, and sprints
- [TASK-TTRACK-0072](../all_tasks/TASK-TTRACK-0072.md) Build and change epic trees
- [TASK-TTRACK-0073](../all_tasks/TASK-TTRACK-0073.md) Write, copy, and refuse comment changes
- [TASK-TTRACK-0074](../all_tasks/TASK-TTRACK-0074.md) Change several cards in one publish
- [TASK-TTRACK-0075](../all_tasks/TASK-TTRACK-0075.md) Run the end-to-end suite in Docker
- [TASK-TTRACK-0076](../all_tasks/TASK-TTRACK-0076.md) Run the end-to-end suite in GitHub Actions
## Comments
<!-- ### COMMENT -->
