# Make it clear how to contribute

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0088 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

`CONTRIBUTING.md` has the right facts, but the steps for a first change are spread among 1,300 words about recording guides, Docker, and maintaining the tracker. Give a newcomer one short path from an idea to a merged change, and move the rest to a development guide.

### Implementation

1. Rewrite `CONTRIBUTING.md` in this order, each part a few lines long:
   - **Ask or report.** Questions go to GitHub Discussions, bugs and ideas to GitHub Issues, and security problems to `SECURITY.md`.
   - **Before you write code.** Open an issue first for a new field, link type, or hook behavior. A small fix needs no issue.
   - **Set up and test.** The commands to install, run the unit tests, and check the types.
   - **Open a pull request.** Fork, branch from `main`, make one change with its test, and add a line to `CHANGELOG.md` when users would notice it. Say what the tests in GitHub Actions check.
   - **What happens next.** One person reviews, without a promised time. Say what gets a change declined: no test, several changes in one, or a conflict with the specification.
   - **Work done with AI agents.** It is welcome. The person who opens the pull request understands it, has tested it, and answers for it.
2. Say that contributors do not edit `task-tracking/`. The maintainer creates a card for accepted work, with a link to the issue. Card numbers from several forks would collide, and only `git publish` renumbers them.
3. Move the rest to `docs/development.md`: the end-to-end tests in Docker, recording the guides, the development tools, the hooks for the live tracker, and the release steps.
4. Start `docs/architecture.md` with half a page on what one commit does: the hook places new cards, applies the changed ones, updates the cards they link to, checks the result, and stages it. Name the module for each step.
5. Add the forms under `.github/`:
   - `ISSUE_TEMPLATE/bug_report.yml` asks for the version, the system, the Python and Git versions, the command, its output, and a small card that shows the problem.
   - `ISSUE_TEMPLATE/idea.yml` asks for the problem, not only the solution.
   - `ISSUE_TEMPLATE/config.yml` links to Discussions and to the private security report.
   - `pull_request_template.md` asks what changes for users and how it was tested.
6. Add `CODE_OF_CONDUCT.md` with the Contributor Covenant 3.0 and a contact address chosen by the maintainer.
### Tests

- In a clean container, following only `CONTRIBUTING.md` leads from a clone to passing tests.
- GitHub shows both issue forms and the pull request text. Check them in the public repository after TASK-TTRACK-0090.
### Delivery

A newcomer can report a problem or propose a change after reading one page.
## Epics
## Depends on
- is blocked by [TASK-TTRACK-0087](TASK-TTRACK-0087.md) Move the design documents to docs/
- blocks [TASK-TTRACK-0090](TASK-TTRACK-0090.md) Publish the repository and release 0.1.0
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
