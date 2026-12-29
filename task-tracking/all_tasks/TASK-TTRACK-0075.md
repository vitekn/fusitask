# Run the end-to-end suite in Docker

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0075 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Run the suite in a clean container, the one the GitHub Actions job runs, so a CI run reproduces locally and on other CI systems.

### Implementation

1. Add `e2e/Dockerfile` from `python:3.10-slim` with Git and `markdown-it-py`, copying the repository and running `python -m unittest discover -s e2e` with `TTRACK_E2E_REPORTS=/reports`.
2. Document in `CONTRIBUTING.md` how to build the image and run it with `/reports` mounted, and that its exit status is the suite's.
### Tests

- The image runs the suite with no Git identity or global configuration from the host, and the reports appear in the mounted folder.
- A failing scenario makes the container exit with status 1.
### Delivery

One `docker run` gives the suite's result and reports on any machine with Docker.
### Notes

The GitHub Actions job ([TASK-TTRACK-0076](TASK-TTRACK-0076.md)) builds and runs this image.
## Epics
- [EPIC-TTRACK-0011](../all_epics/EPIC-TTRACK-0011.md)
## Depends on
- is blocked by [TASK-TTRACK-0069](TASK-TTRACK-0069.md) Ship a tracker and report each step
- blocks [TASK-TTRACK-0076](TASK-TTRACK-0076.md) Run the end-to-end suite in GitHub Actions
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
