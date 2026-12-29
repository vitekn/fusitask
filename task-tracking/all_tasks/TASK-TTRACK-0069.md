# Ship a tracker and report each step

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0069 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Add the harness the other scenarios use, following the [contracts](../all_epics/EPIC-TTRACK-0011.md#contracts), and its first scenario: setting up the repository as `product/tracker-repo/README.md` shows.

### Implementation

1. Run the setup by hand in a temporary folder: `python3 product/ship_product.py <name>`, then the commands under "Set up the repository" in the shipped `README.md`, with a local bare repository as `origin`. Record each command and its output.
2. Add `e2e/harness.py` with `ShippedTracker`, which performs that setup in a temporary directory, with a `python3` on `PATH` that runs this interpreter. Set `user.name`, `user.email`, and `ttrack.account` in each repository it creates, and run Git with `GIT_CONFIG_GLOBAL` set to an empty file, `GIT_CONFIG_NOSYSTEM=1`, and `GIT_TERMINAL_PROMPT=0`, so no host setting or prompt affects a run. Pass every commit message with `-m`. Give it `run(purpose, *command)`, `publish(purpose)` for `git publish`, `check(purpose)` for `python3 git-store/ttrack.py --check`, `copy_template(template, path, **placeholders)`, and `edit(path, old, new)`. Each returns the exit status and output, and records the step.
3. Add `E2ETestCase`, whose tests get a `ShippedTracker` and write the report the contracts describe. On failure, add the report path and the failed step to the message.
4. Add `e2e/test_setup.py`: the setup commits the starter, `git publish` pushes to `origin`, and a clone set up as the README says commits through its own hooks.
5. Add the e2e command to `CONTRIBUTING.md`.
### Tests

- The setup scenario passes and writes its report.
- A step whose expectation fails ends the test with a message naming the report and the step, and the report holds that step's output.
- The setup scenario passes with a host `~/.gitconfig` that sets another user, a commit template, and `commit.gpgsign`.
### Delivery

`python -m unittest discover -s e2e` ships a tracker, sets it up, and reports each step.
## Epics
- [EPIC-TTRACK-0011](../all_epics/EPIC-TTRACK-0011.md)
## Depends on
- blocks [TASK-TTRACK-0070](TASK-TTRACK-0070.md) Create each kind of card from its template
- blocks [TASK-TTRACK-0075](TASK-TTRACK-0075.md) Run the end-to-end suite in Docker
- blocks [TASK-TTRACK-0076](TASK-TTRACK-0076.md) Run the end-to-end suite in GitHub Actions
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
