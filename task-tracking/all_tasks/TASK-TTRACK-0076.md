# Run the end-to-end suite in GitHub Actions

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0076 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Run the [end-to-end suite](../all_epics/EPIC-TTRACK-0011.md) on every push and pull request, and keep its reports with the run.

### Implementation

1. Add `.github/workflows/e2e.yml`, triggered on `push` and `pull_request`, with one job on `ubuntu-latest`: check out the repository, build the image from `e2e/Dockerfile`, and run it with a folder under `runner.temp` mounted at `/reports`.
2. Upload that folder with `actions/upload-artifact` as `e2e-reports`, also when the suite fails.
3. Add the workflow and where to find its reports to `CONTRIBUTING.md`.
### Tests

- A push runs the job, the setup scenario passes, and the run has the `e2e-reports` artifact.
- On a branch with a step whose expectation fails, the job fails and its artifact holds the failed step's report.
### Delivery

Each push and pull request shows the suite's result, and its reports are attached to the run.
### Notes

The unit tests and mypy stay out of this workflow.
## Epics
- [EPIC-TTRACK-0011](../all_epics/EPIC-TTRACK-0011.md)
## Depends on
- is blocked by [TASK-TTRACK-0069](TASK-TTRACK-0069.md) Ship a tracker and report each step
- is blocked by [TASK-TTRACK-0075](TASK-TTRACK-0075.md) Run the end-to-end suite in Docker
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
