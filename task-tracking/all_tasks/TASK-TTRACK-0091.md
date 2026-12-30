# Offer the tracker as a GitHub template repository

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0091 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

To try the product, a user now clones it, ships a tracker, and creates a repository. With a GitHub template, they press "Use this template", clone their own tracker, and install the hooks.

### Implementation

1. Ship a tracker with `product/ship_product.py` and push it to a new repository, `vitekn/fusitask-tracker`, marked as a template. Use branch `main`, the starter's `defaultBranch`.
2. In `README.md`, make the template the first way to start: use the template, clone, run `install-hooks.py`, and create a project. Keep the way with `ship_product.py` below it, for other Git hosts.
3. Add a step to the release instructions: ship the new version into the template repository, commit it with the version number, and tag it.
### Tests

- A tracker made from the template goes from clone to its first published project with the README's commands.
- The same tracker works when mounted in a code repository with `git submodule add`.
### Delivery

A GitHub user has a working tracker after one click and three commands.
### Notes

A trial with a local copy of such a repository worked from clone to the first `git publish`. A tracker made from the template does not follow it. It upgrades as "Upgrade the tools" describes.
## Epics
## Depends on
- is blocked by [TASK-TTRACK-0090](TASK-TTRACK-0090.md) Publish the repository and release 0.1.0
- blocks [TASK-TTRACK-0092](TASK-TTRACK-0092.md) Announce the project
- blocks [TASK-TTRACK-0105](TASK-TTRACK-0105.md) Upgrade a tracker with fusitask.py --upgrade
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
