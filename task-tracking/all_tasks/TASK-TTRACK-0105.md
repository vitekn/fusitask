# Upgrade a tracker with fusitask.py --upgrade

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0105 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

A tracker made from the template does not follow it, so its owner upgrades by hand. Add a command that lists the new releases and installs one:

```sh
python3 git-store/fusitask.py --upgrade          # list the new releases
python3 git-store/fusitask.py --upgrade v0.2.0   # install one, without publishing it
```

The releases are the `v<major>.<minor>.<patch>` tags of the [template repository](https://github.com/vitekn/fusitask-tracker), which the tracker names as its Git remote `template`.

### Implementation

1. In `fusitask.py`, add `--upgrade [TAG]` to the modes, with an optional value. Run it before the code version check, as `--publish` does. Put the work in a new `fusitask/upgrade.py`.
2. Without the remote `template`, print how to add it and return 1:

   ```sh
   git remote add template https://github.com/vitekn/fusitask-tracker.git
   ```

3. Run `git fetch --tags template`. The new releases are the tags with a higher version than `fusitask.__version__`. Compare the three parts as numbers, so that `v0.10.0` comes after `v0.9.0`, and ignore other tags.
4. Without `TAG`, print each new release from the oldest to the newest as `<tag>: <first line of the commit message>` and return 0. When there is none, say that the installed version is the latest.
5. With `TAG`, change nothing and return 1 in these cases:
   - `TAG` is not one of the new releases. Print the list.
   - `git status --porcelain` lists a file. Say to run `git publish` first.
   - `alias.publish` is not set. The installer leaves it out for a tracker embedded in a code repository, where the upgrade would replace the project's own `README.md`.
6. Install the release:
   - Replace the tools with `git checkout --no-overlay <TAG> -- git-store`, which also deletes the files that the release dropped.
   - Run `git checkout <TAG> -- README.md tracking/README.md tracking/docs tracking/templates`. This keeps files that the user added there. Leave out `tracking/CONFIG`, which holds the user's settings.
   - Run the new `git-store/fusitask.py --compare` in a new process, which migrates the cards when the file format changed.
   - Stage everything with `git add -A`.
7. Stop without a commit. Say to check the upgrade with `git diff --cached` and then run `git publish`, or to undo it with `git reset --hard`. When a command in step 6 fails, print its error and how to undo, and return 1.
8. In `product/tracker-repo/README.md`, replace the manual steps of "Upgrade the tools" with the command. Say to run `git publish` first, and that the upgrade replaces edited templates and guides, which `git diff --cached` shows.
9. In the release steps of `docs/development.md`, make the first line of the template's commit message say what changed and whether the cards migrate. It is "Fusitask 0.2.0" now, which would repeat the tag in the list.
10. Add `upgrade.py` and `--upgrade` to the component table in `docs/technical-specification.md`, and update `CHANGELOG.md`.
### Tests

Use a local repository with release tags as `template`.

- Without the remote, both forms print the `git remote add` command, return 1, and change nothing.
- The list has only newer releases, with `v0.9.0` before `v0.10.0`. With the latest release installed, the command says so and returns 0.
- An unknown tag, the installed version, an uncommitted edit, an untracked file, and a missing `git publish` are each refused, and the files stay as they were.
- After an upgrade, `git-store/` equals the release, without the files it dropped. `tracking/CONFIG` and a template that the user added are unchanged, and nothing is committed or pushed.
- An upgrade that changes the file format shows the migrated cards in `git diff --cached`. `git publish` then commits and pushes them, and `--check` finds no problem.
- `git reset --hard` after an upgrade restores the old version and leaves `git status` empty.
### Delivery

The owner of a tracker sees the new releases and installs one with two commands, and checks the result before sharing it. Other clones only pull.
### Notes

A tracker at 0.1.0 does not have the command, so its first upgrade follows the manual steps in its own README.

A trial of the Git commands with a simulated release worked, with a changed file format and a new card on `origin`. When someone publishes a change to a migrated card between the upgrade and `git publish`, that card conflicts and `git publish` says how to continue.
## Epics
## Depends on
- is blocked by [TASK-TTRACK-0091](TASK-TTRACK-0091.md) Offer the tracker as a GitHub template repository
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
