# Run every test in GitHub Actions

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0085 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

GitHub Actions runs only the end-to-end suite, on Python 3.10. Run the unit tests, the type check, and the tracker check on every push and pull request too, on the oldest Python we support and on the newest one.

### Implementation

1. Rename `.github/workflows/e2e.yml` to `tests.yml` and its title to "Tests". Run it on pull requests and on pushes to `main`.
2. Add a `unit` job on `ubuntu-latest` with a matrix of Python 3.10 and 3.15. It installs `./product/git-store` in editable mode with `mypy`, then runs these as separate steps:
   - the unit tests: `python -m unittest discover -s tests -v`
   - the type check: `python -m mypy --config-file product/git-store/pyproject.toml`
   - the tracker check: `check_task_tracking.py`
3. Run the `e2e` job on the same two versions. In `e2e/Dockerfile`, take the version from a build argument, `ARG PYTHON=3.10`. Add the version to the name of the uploaded reports, because two jobs cannot upload under one name.
4. Update the actions: `checkout`, `setup-python`, and `upload-artifact` are at version 7.
5. Fix `test_malformed_comment_records_are_parse_errors` in `tests/test_card_changes.py`. It expects the words "day is out of range", which Python changed in 3.14. Match `day .*range` instead. The product is right on both versions.
6. In `CONTRIBUTING.md`, name the workflow and what it runs.
### Tests

- The workflow passes on a branch, with one result per job and Python version.
- A pull request that breaks a unit test, a type, or a tracker card fails the matching step.
### Delivery

Every push to `main` and every pull request shows whether all the tests pass on Python 3.10 and 3.15.
### Notes

- Checked in a Python 3.15 container: the type check, the tracker check, and all 46 end-to-end tests pass, and the test in step 5 is the only unit test that fails.
- Windows and macOS are in TASK-TTRACK-0086.
## Epics
## Depends on
- blocks [TASK-TTRACK-0086](TASK-TTRACK-0086.md) Run the tests on Windows and macOS
- blocks [TASK-TTRACK-0090](TASK-TTRACK-0090.md) Publish the repository and release 0.1.0
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
