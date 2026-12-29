# Run the tests on Windows and macOS

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0086 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

The README gives Windows commands, but no test has run on Windows or macOS. Run the suites there, and fix what fails or stop promising it.

### Implementation

1. In `tests.yml`, add `windows-latest` and `macos-latest` with Python 3.15 to the `unit` job. Add a job that runs the end-to-end suite on both without Docker: `python -m unittest discover -s e2e -v`.
2. Add `.gitattributes` with `* text=auto eol=lf`. Git for Windows converts line endings on checkout by default, and the tests compare exact text.
3. Turn on `core.symlinks` before the checkout on Windows. `task-tracking/git-store`, `docs`, `templates`, and `README.md` are symbolic links, and the live tracker tests read through them.
4. Fix each failure in the product. Skip a test only when the platform cannot do what it tests, and give the reason in the skip.
5. If Windows needs more than small fixes, take the Windows commands out of the READMEs for 0.1.0, say that it is untested, and open a task for the rest.
### Tests

- Both suites pass on both systems, or the README says which system is not supported yet.
- On Windows, the end-to-end suite installs the hooks and publishes a card, so Git runs the hooks through its own shell.
### Delivery

The README names only systems that the tests cover.
## Epics
## Depends on
- is blocked by [TASK-TTRACK-0085](TASK-TTRACK-0085.md) Run every test in GitHub Actions
- blocks [TASK-TTRACK-0090](TASK-TTRACK-0090.md) Publish the repository and release 0.1.0
- blocks [TASK-TTRACK-0096](TASK-TTRACK-0096.md) Rename staged drafts in the index of the commit in progress
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
