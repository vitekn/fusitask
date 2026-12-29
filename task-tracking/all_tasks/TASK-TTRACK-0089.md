# Prepare the README for launch

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0089 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

A visitor decides within a minute whether to try the project. Below the mission, show it working, and answer the first questions: how it differs from what they use now, and where to get help.

### Implementation

1. Below the mission, show `guides/project-and-task.gif` with alternative text. Keep the links to the other guides.
2. After "Status", add "How it compares", a table with GitHub Issues, Backlog.md, and git-bug. For each, say where tasks are stored, whether they work offline, how an agent reads them, and when it is the better choice. Take the Backlog.md points from "Considered and not adopted" in `docs/roadmap.md`. Check every statement against that project's current documentation.
3. In the quick start, clone the release: `git clone --branch v0.1.0`.
4. Add "Get help" with links to Discussions and Issues.
5. Add one badge, for the result of the tests on `main`.
### Tests

- The quick start works from top to bottom in a clean container with only Git and Python.
- The README shows correctly on GitHub in light and dark themes, including the GIF.
### Delivery

The README shows the product, says who it is for, and says when another tool fits better.
### Notes

The clone command and the badge work once TASK-TTRACK-0090 has published the repository and its tag.
## Epics
## Depends on
- is blocked by [TASK-TTRACK-0084](TASK-TTRACK-0084.md) Rename the product to Fusitask and put its mission in the README
- blocks [TASK-TTRACK-0090](TASK-TTRACK-0090.md) Publish the repository and release 0.1.0
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
