# Fusitask

[![Tests](https://github.com/vitekn/fusitask/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/vitekn/fusitask/actions/workflows/tests.yml?query=branch%3Amain)

**Fusitask is a task tracker where people and AI agents are equal collaborators.** Every task is a Markdown file in Git, next to your code. People and agents read the same cards, edit them the same way and pass the same checks, whether they work together or on their own.

- **For AI: everything at once.** An agent opens the files and sees every task, link and comment. There's no API or connector to set up.
- **For people: clear structure, no remote system.** Cards have fields, statuses and sprints. Read, edit and commit them offline in any editor, and share when you're ready.
- **For both: quick to get around.** Related cards link to each other. Edit one side and the commit updates the other.
- **For reports: the history is already there.** Git records who changed each card, what changed and when. Ask an agent "what did we finish each week?", or write a short script. There's no export and no reporting tool to set up.
- **For teams: a small start.** There's no server, database or account, just a Git repository.

![Terminal recording: a script creates the project SHOP, a task is written in a text editor, and git publish gives it the ID TASK-SHOP-0001 and lists it in the project](guides/project-and-task.gif)

This recording creates a project and its first task. `git publish` commits every change and pushes it.

## Status

Fusitask is at version 0.2.0, an early version. The file format can still change, and a release that changes it migrates your cards on the first commit after you upgrade.

| Works today | [Planned](docs/roadmap.md) |
| --- | --- |
| Cards for projects, epics, tasks, sprints, and users | A browser viewer, then browser editing |
| Commit hooks that update, check, and number cards | Permission and comment author checks on a shared server |
| Custom fields, task workflows, and dependencies | An archive workflow for finished work |
| Sprint scheduling, closing, and reopening | |
| `git publish`, which takes in others' work and renumbers your new cards when an ID is taken | |

## How it compares

| | Where tasks live | Works offline | How an agent reads them | Choose it when |
| --- | --- | --- | --- | --- |
| **Fusitask** | Markdown files in Git | Yes | Opens the files | You want people and agents to edit the same files, and each commit to check them |
| [GitHub Issues](https://docs.github.com/en/issues) | On GitHub | No | Through GitHub's CLI, API, or MCP server | People outside your team report problems, or you want tasks, pull requests, and notifications in one place |
| [Backlog.md](https://github.com/MrLesk/Backlog.md) | Markdown files, in Git or a plain folder | Yes | Runs the `backlog` command | You want a board in the browser or terminal today |
| [git-bug](https://github.com/git-bug/git-bug) | Git objects, apart from your files | Yes | Runs the `git bug` command or calls its GraphQL API | You want no task files in your checkout, or you sync with GitHub, GitLab, or Jira |

Backlog.md is the closest to Fusitask. It asks people and agents to change tasks through its command or its interfaces, not in the files. In Fusitask you edit the files, and the commit checks them and updates the linked cards.

This table follows each project's documentation in December 2026.

## Quick start

You need Python 3.10 or newer, and Git with [your name and email set](https://git-scm.com/book/en/v2/Getting-Started-First-Time-Git-Setup). On Windows, use `py -3` instead of `python3` and run the commands in Git Bash.

1. Create your tracker repository. On GitHub, open the [fusitask-tracker](https://github.com/vitekn/fusitask-tracker) template, choose **Use this template**, then **Create a new repository**, and name it `my-tracker`. Clone it and install the commit hooks:

   ```sh
   git clone https://github.com/<your-account>/my-tracker.git
   cd my-tracker
   python3 git-store/install-hooks.py --tracking-root tracking --publish
   ```

   For another Git host, or to try Fusitask without an account, [create the tracker without the template](#create-the-tracker-without-the-template) and continue with step 2.

2. Create a project and publish it. It comes with an empty backlog sprint, `SPRINT-SHOP-0001`.

   ```sh
   python3 git-store/create-project.py SHOP
   git publish
   ```

   `git publish` commits every change and pushes it to `origin`. Without that remote, it only commits.

3. Save your first task as `tracking/all_tasks/address.md`. Any filename works, and `0000` asks for the next free number.

   ```markdown
   # Validate the shipping address

   ## Fields

   | Name | Value |
   | --- | --- |
   | FIELD_ID | TASK-SHOP-0000 |
   | FIELD_ASSIGNEE | |
   | FIELD_STATUS | TODO |

   ## Description

   Reject an address without a postcode.
   ```

4. Commit. The hook numbers the task and lists it in the project.

   ```sh
   git add -A
   git commit -m "Add the address task"
   ```

   The output includes `fusitask: placed address.md as TASK-SHOP-0001.md`.

5. Plan the task: in `tracking/all_sprints/SPRINT-SHOP-0001.md`, add one line under `### TODO`, then run `git commit -am "Plan the address task"`.

   ```markdown
   - TASK-SHOP-0001
   ```

`git show` now shows both cards. The hook completed the line you wrote in the sprint:

```diff
 ### TODO
+- [TASK-SHOP-0001](../all_tasks/TASK-SHOP-0001.md) Validate the shipping address Assignee:[]
 ### IN_PROGRESS
```

It also added the other side to the task, under `### Backlog`:

```diff
 ### Backlog
+- [SPRINT-SHOP-0001](../all_sprints/SPRINT-SHOP-0001.md) Backlog [OPEN]
 ## Comments
```

### Create the tracker without the template

Get Fusitask and create a tracker repository next to it:

```sh
git clone --branch v0.2.0 https://github.com/vitekn/fusitask.git
python3 fusitask/product/ship_product.py my-tracker
cd my-tracker
git init -b main
python3 git-store/install-hooks.py --tracking-root tracking --publish
git add -A
git commit -m "Initialize tracker"
```

To share it, create an empty repository on your Git server and push the tracker there:

```sh
git remote add origin <tracker-url>
git push -u origin main
```

### Put the tasks next to your code

Run `git publish` in `my-tracker` to push your commits. Then, in your code repository, mount the tracker as a submodule:

```sh
git submodule add <tracker-url> task-tracking
git commit -m "Add task tracker"
cd task-tracking
python3 git-store/install-hooks.py --tracking-root tracking --publish
```

[Use it as a submodule](product/tracker-repo/README.md#use-it-as-a-submodule) covers the other clones of your code. A tracker also works on its own, in a folder beside the code.

Next, see the [workflow guide](product/git-store/starter/docs/workflows.md) for day-to-day edits. The README in your new repository covers sharing it with a team and upgrading.

## Guides

Short terminal recordings of everyday work, as GIFs:

- [Create a project and its first task](guides/project-and-task.gif)
- [Build an epic tree and relate tasks](guides/epics-and-relations.gif)
- [Plan, reschedule, and start a sprint](guides/sprint-planning.gif)
- [Create a user profile and assign work](guides/user-cards.gif)
- [Comment on a task](guides/comments.gif)

They save with `git publish`, which commits every change and pushes it to `origin`. To get this command, add `--publish` when you run `install-hooks.py`. Otherwise, use `git add -A` and `git commit`.

## Documentation

- [Workflow guide](product/git-store/starter/docs/workflows.md): create, find, plan, and comment on work.
- [Format guide](product/git-store/starter/docs/format.md): the cards, fields, links, and configuration.
- [AI skill](product/git-store/skills/task-tracker/SKILL.md): teaches Claude Code and Codex to edit the tracker.
- [Agent profile](product/git-store/starter/docs/workflows.md#give-your-agent-a-profile): assign tasks to an agent and let it sign its own comments.
- [Product guide](product/README.md): ship a tracker repository, or add a tracker to an existing one.
- [Technical specification](docs/technical-specification.md) and [architecture](docs/architecture.md): the design and the Python model.
- [Roadmap](docs/roadmap.md): what is delivered, what comes next, and ideas.
- [Changelog](CHANGELOG.md): what changed in each version.

## Get help

- Ask questions in [GitHub Discussions](https://github.com/vitekn/fusitask/discussions).
- Report bugs and suggest ideas in [GitHub Issues](https://github.com/vitekn/fusitask/issues).

## Develop

There is nothing to install. Run the unit tests from the repository root with Python 3.10 or newer:

```sh
PYTHONPATH=product/git-store/fusitask/src python3 -m unittest discover -s tests -v
```

[CONTRIBUTING.md](CONTRIBUTING.md) shows how to propose a change, and the [development guide](docs/development.md) covers the repository layout, the development tools, and releases. Report security problems as [SECURITY.md](SECURITY.md) describes.

## License

Fusitask is available under the [MIT License](LICENSE).
