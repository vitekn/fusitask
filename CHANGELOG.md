# Changelog

Each version lists the changes that users of the tracker would notice, and says when an upgrade migrates the cards. The first commit after such an upgrade rewrites the cards and must contain no other tracker edits. See [Upgrade the tools](product/tracker-repo/README.md#upgrade-the-tools).

## Unreleased

## 0.2.0 (2026-12-31)

### Added

- A [template repository](https://github.com/vitekn/fusitask-tracker) on GitHub. Choose "Use this template" to create your own tracker, then clone it and install the hooks.
- `fusitask.py --upgrade` lists the new releases, and `fusitask.py --upgrade <tag>` installs one. It stops before the commit, so you can check the result and then run `git publish`. A tracker at 0.1.0 does not have the command: upgrade it once by hand, as its README describes.

### Changed

- New trackers use the branch `main` instead of `master`, in `defaultBranch` and in the guides. Existing trackers keep their branch.

## 0.1.0 (2026-12-29)

The first release.

### Added

- Markdown cards for projects, epics, tasks, sprints, and user profiles, with templates, a format guide, and a workflow guide.
- Commit hooks that number new cards, update both sides of each relationship, check the cards that changed, and stage the result.
- Sprints with schedules that start, close, and reopen when you move a row between lists.
- Task dependencies, nested epics, assignees, and comments. The commit gives each new comment its own ID and refuses deleting a committed one.
- Project epic lists that show each epic's title and nest each epic under its parent. Moving a row changes the epic's parent, refuses a move that would close a cycle, and the check reports a row that disagrees with the epic cards. A row must be indented where Markdown nests it, so a note cannot change the nesting unnoticed.
- Configurable task statuses and custom fields.
- Scripts to ship a tracker repository, install the hooks, create a project, preview changes, and check every card with `fusitask.py --check`.
- An optional `git publish` command that takes in what others published, commits, and pushes everything in one step. It also pushes commits left behind by a rejected push. When someone published a card with the number of your new task, epic, or sprint, yours takes the next free number. In a clone that already has the command, the first commit after pulling the new `git-store/` updates it.
- A `task-tracker` skill for Claude Code and Codex.
- The MIT License.

### File format

- Card fields are rows of a Markdown table. `CONFIG/code-version` is 1.
- Trackers created before this release, with `{FIELD_NAME}:{VALUE}` rows, are migrated on the first commit after the upgrade.
