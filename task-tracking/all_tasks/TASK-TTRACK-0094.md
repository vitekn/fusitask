# Set up a tracker with one command from PyPI

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0094 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Outside GitHub, creating a tracker takes a clone and several commands. Publish the package on PyPI, so that `pipx run fusitask init my-tracker` creates one.

### Implementation

1. Add the command `fusitask init <folder>`: ship the tracker as `ship_product.py` does, create the Git repository, install the hooks, and make the first commit. Take `--publish` as the installer does. Refuse a folder that is not empty.
2. Install the hooks with the Python that Git will find later, not the one in the temporary environment of `pipx run`. The installer saves the path of the Python it runs with, and that environment gets deleted.
3. Put the tracker's files in the wheel: `tracker-repo/`, `git-store/`, and its starter. The package holds only the Python modules now. `ship_product.py` and the command use the same function.
4. Complete `pyproject.toml`: `license = "MIT"` with the licence file, the README, the project's addresses, and the supported Python versions. The current `license = {text = "MIT"}` is deprecated.
5. Add a workflow that builds and publishes the package when a version tag is pushed, with PyPI's trusted publishing, so that no password is stored.
6. Make the command the first way to start in the README for hosts other than GitHub.
### Tests

- In a clean container, the published package creates a tracker, and `git commit` still runs the hooks after the `pipx` cache is deleted.
- The files that `fusitask init` writes are the same as those from `ship_product.py`.
### Delivery

A user on any Git host sets up a tracker with one command. Each tracker still keeps its own copy of the tools in `git-store/`, so everyone in a team uses the same version.
## Epics
## Depends on
- is blocked by [TASK-TTRACK-0090](TASK-TTRACK-0090.md) Publish the repository and release 0.1.0
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
