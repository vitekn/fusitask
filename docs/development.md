# Development guide

This guide is for work beyond a first change. [CONTRIBUTING.md](../CONTRIBUTING.md) shows how to set up, test, and propose one.

## Repository layout

- [product/](../product/README.md) contains the installable product. Edit its code, templates, and product guides in place.
- [task-tracking/](../task-tracking/projects/TTRACK/readme.md) is the live tracker used to develop and exercise Fusitask.
- [tests/](../tests/) contains the automated tests. Keep release and CI tooling at the repository root, alongside the tests and tracker.

The [technical specification](technical-specification.md) describes the product, [architecture](architecture.md) describes what a commit does and the Python model, and the [roadmap](roadmap.md) holds the plans.

The live tracker mirrors the release layout with `task-tracking/git-store/` linked to `product/git-store/`. Its quick start, `docs/`, and `templates/` link to files in that component's starter. Our tracker data lives alongside those links.

## Branches

These rules are for the maintainer. Other contributors work in a fork and leave `task-tracking/` unchanged, as [CONTRIBUTING.md](../CONTRIBUTING.md#open-a-pull-request) describes.

- **Code, guides, and skills** go through a pull request, even when you work alone. Create a short-lived branch from `main` for each task. When the [checks](#checks-on-github) pass, squash and merge it, so that each change is one commit on `main`. There is no permanent development branch.
- **New tracker cards** go straight to `main`. Cards created on two branches would get the same numbers, because `git publish` renumbers them only against the branch of the same name on `origin`.
- **Existing tracker cards** can change in a pull request, for example to set a task to `DONE` with its code.
- **Releases** are prepared in a pull request too. Tag the merged commit on `main` once its checks pass, then continue with the [release steps](#release).

The [template repository](https://github.com/vitekn/fusitask-tracker) has only `main`, with one commit and one tag for each release.

## End-to-end tests

Run `python3 -m unittest discover -s e2e -v` from the repository root. Each scenario ships the product with `product/ship_product.py` into a temporary folder, sets up the repository and a local `origin` as the shipped `README.md` shows, and edits cards and runs `git publish` as a user would. It needs only Git, and ignores your Git configuration. Each test writes a Markdown report of its steps, with each command, exit status, output, and the files its commit changed, to the folder in `FUSITASK_E2E_REPORTS`, or `fusitask-e2e-reports` in the system's temporary folder. A failed test names its report and the step that failed.

To run the suite in a clean container, with only Python and Git installed, build the image from the repository root and run it with a reports folder mounted at `/reports`:

```sh
docker build -f e2e/Dockerfile -t fusitask-e2e .
mkdir -p /tmp/fusitask-e2e-reports
docker run --rm --user "$(id -u):$(id -g)" -v /tmp/fusitask-e2e-reports:/reports fusitask-e2e
```

The image copies the working tree, so rebuild it after a change. The container exits with the suite's status, and a failed test names its report under `/reports`. `--user` makes you the owner of the reports. To use another Python version, add `--build-arg PYTHON=3.15` to the build.

## Checks on GitHub

The [Tests workflow](../.github/workflows/tests.yml) runs on every pull request and every push to `main`, on Linux with Python 3.10 and 3.15, and on Windows and macOS with Python 3.15:

- `unit` runs the unit tests, the type check, and the [tracker check](#development-tools). Each is its own step and runs even when an earlier one fails.
- `e2e` runs the end-to-end suite in its image, on Linux.
- `e2e-without-docker` runs the same suite directly on Windows and macOS, whose runners cannot run the image.

The reports of the end-to-end suite, also those of a failed run, are in the `e2e-reports-` artifacts on the run's summary page, named by Python version or system.

## Terminal guides

[guides/](../guides/) holds recorded guides for users. Each `.tape` file is a [VHS](https://github.com/charmbracelet/vhs) script that types the steps into a real shell and editor, in a tracker that [setup.sh](../guides/setup.sh) ships from this checkout, and writes a GIF beside it. A tape fails when the product does not print the output it waits for. Pass `seed` to the setup script to start with project `SHOP`, three epics, and three tasks. After a change that a guide shows, record it again from the repository root, naming its tape:

```sh
docker build -f guides/Dockerfile -t fusitask-guides .
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/guides:/vhs" fusitask-guides project-and-task.tape
```

## Development tools

To validate the live tracker, run `python3 product/git-store/fusitask/src/check_task_tracking.py`. The script loads the Git store directly from this checkout. It checks that the `CONFIG` files and each project's `config.md` sprint settings load, then reads every card and reports a card that fails to parse, a card whose path differs only in case from another card's, a `FIELD_ID` that differs from the filename, a link or assignee that names a missing card, a link whose path does not lead to the card of its ID, a sprint whose `FIELD_STATE` differs from the project list that names it, a comment ID used in more than one task, an epic listed twice in a project, an epic listed as a child by two parents, a cycle in the epic tree, and a project epic row that is not nested under the epic's listed parent, or not at the top level when the project lists no parent. The check prints diagnostics with file paths and line numbers and exits with status 1 when it finds a problem.

The maintainer edits the live tracker, so other contributors do not need its hooks. To edit it, install the [Git hooks](../product/git-store/README.md#git-hooks) in your clone with `python3 product/git-store/install-hooks.py --tracking-root task-tracking`. Each commit then applies changed tracker cards, checks the cards that changed, and stages it.

To apply changed cards without committing, for example to preview what the hook will write, run `python3 product/git-store/fusitask.py --compare`. It takes one changed card at a time in path order. It compares the card with its committed version, then writes it together with the cards its changes loaded. The next changed card is read again from disk. Each stdout row shows a written card's ID and which versions loaded. Edited cards show `old, working` and new cards show `working`. On stderr, the driver logs the old and new values for each changed field and the ordered Markdown rows for each changed link section. `None` means the field or section was absent on that side. An empty epic assignee value (`''`) means the row is present and unassigned. Changes to an epic's assignee update the affected users' `Epics` lists. Running the driver without arguments loads and writes each entity.

To create a project, run `python3 product/git-store/create-project.py DEMO`. This creates `task-tracking/projects/DEMO/` with its sprint lists and an empty backlog sprint.

The commit hook places epic, task, and sprint drafts: every new file in those folders, staged or untracked. To place them without committing, run `python3 product/git-store/fusitask.py --place-files`. Put drafts directly in `all_epics/`, `all_tasks/`, or `all_sprints/` under the tracking root. For an arbitrarily named draft, add an ID under `## Fields`, such as `| FIELD_ID | EPIC-TTRACK-0000 |`, `| FIELD_ID | TASK-TTRACK-0000 |`, or `| FIELD_ID | SPRINT-TTRACK-0000 |`. The command assigns the next number for each project and entity type. A new profile in `all_users/` gets a capitalized filename, so `ana_silva.md` becomes `Ana_Silva.md`. If a card fails to parse, fix it and rerun. Earlier placements are kept.

Run the [tracker exercise](../task-tracking/projects/TTRACK/readme.md#exercise-the-python-core) with `PYTHONPATH=product/git-store/fusitask/src python3 -m unittest discover -s tests -p test_live_tracker.py -v`. It reads the live tracker and tests editing and scheduling in a temporary copy. Tests that modify configuration use temporary copies of the starter.

## Change the file format

A change that makes committed cards unreadable also needs a migration step in the same release. See [Change the file format](../product/git-store/README.md#change-the-file-format).

## Release

Commit the installable files in `product/` and run the checks for the components being released. Tag the checked commit with a version such as `v0.1.0`. Users select the tag and follow the [product guide](../product/README.md) in that checkout. A viewer release includes browser-ready assets in the tagged tree.

For each release:

1. Run `python3 tools/prepare_release.py 0.2.0` with the new version. It sets `__version__` in `product/git-store/fusitask/src/fusitask/__init__.py` and the version in the README, under "Status" and in the `git clone` command of the quick start. In [CHANGELOG.md](../CHANGELOG.md), it adds a heading with the version and today's date below `Unreleased`, so the changes listed there become the release's.
2. In the changelog, say under the new heading whether the release migrates the file format.
3. Run the tests, commit, then create and push the tag.
4. Update the [template repository](https://github.com/vitekn/fusitask-tracker), which the README's quick start uses. With the tag checked out and a clone of the template beside this repository, ship the version to a new folder, commit it as the template's whole content, and tag it. `fusitask.py --upgrade` lists the first line of the commit message beside the tag, so say there what changed and whether the upgrade migrates the cards. For version 0.2.0:

   ```sh
   python3 product/ship_product.py ../fusitask-tracker-0.2.0
   cd ../fusitask-tracker
   git rm -rq .
   cp -R ../fusitask-tracker-0.2.0/. .
   git add -A
   git commit -m "<What changed>. <Migrates the cards, or no migration>"
   git tag v0.2.0
   git push origin main v0.2.0
   ```

   Leave the hooks out of this clone, so the commit holds exactly the shipped files. Then delete `../fusitask-tracker-0.2.0`.
