# Publish the repository and release 0.1.0

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0090 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Create the public repository from a single first commit and release version 0.1.0. That commit has to hold everything a visitor sees, so the tasks before it come first.

### Before the first commit

1. In `CHANGELOG.md`, rename "Unreleased" to 0.1.0 with the release date. In `product/README.md`, remove "or `main` until the first release is tagged".
2. Search the files for passwords, keys, private addresses, and paths from your computer. Check the trademarks and the domain name for Fusitask.
3. Choose the email address for the commit. The one set in Git now is a real address, and the first commit would publish it. GitHub's noreply address keeps it private.
### Publish

1. Export the tracked files to an empty folder with `git archive`, create a repository there on branch `main`, and commit once.
2. Create `vitekn/fusitask` on GitHub and push. Set the description to the tagline, and add topics such as `task-tracker`, `git`, `markdown`, and `ai-agents`.
3. Turn on private vulnerability reporting, which `SECURITY.md` depends on, and Discussions.
4. Protect `main`: refuse force pushes and deletion, and require the tests for pull requests. Let the owner bypass this, because `git publish` pushes straight to `main`.
5. When the tests pass, tag `v0.1.0` and create a GitHub Release with the changelog text.
6. Continue in a clone of the new repository and install the hooks there. Keep the old repository private, as an archive.
### Tests

- Without a GitHub login, the README's quick start works from the public address in a clean container.
- "Report a vulnerability" is on the Security tab, and both issue forms open.
- In the new clone, `git publish` pushes a changed card to `main`.
### Delivery

The project is public, with a tagged first release that anyone can install.
### Notes

The tracker's own history starts at the first public commit. Reports on our earlier work and the snapshot of the closed Foundation sprint stay in the old repository.
## Epics
## Depends on
- is blocked by [TASK-TTRACK-0083](TASK-TTRACK-0083.md) Read epic lists and link paths without markdown-it-py
- is blocked by [TASK-TTRACK-0084](TASK-TTRACK-0084.md) Rename the product to Fusitask and put its mission in the README
- is blocked by [TASK-TTRACK-0085](TASK-TTRACK-0085.md) Run every test in GitHub Actions
- is blocked by [TASK-TTRACK-0086](TASK-TTRACK-0086.md) Run the tests on Windows and macOS
- is blocked by [TASK-TTRACK-0087](TASK-TTRACK-0087.md) Move the design documents to docs/
- is blocked by [TASK-TTRACK-0088](TASK-TTRACK-0088.md) Make it clear how to contribute
- is blocked by [TASK-TTRACK-0089](TASK-TTRACK-0089.md) Prepare the README for launch
- blocks [TASK-TTRACK-0091](TASK-TTRACK-0091.md) Offer the tracker as a GitHub template repository
- blocks [TASK-TTRACK-0092](TASK-TTRACK-0092.md) Announce the project
- blocks [TASK-TTRACK-0094](TASK-TTRACK-0094.md) Set up a tracker with one command from PyPI
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
