# Roadmap

The milestones say what is delivered and what comes next. The ideas after them are not scheduled yet.

## Milestones

These are bounded deliverables with their host wiring, not a complete task backlog. Dependencies name the code/capability consumed. No application work is authorized by this document alone.

| ID | Deliverable and included integration | Direct prerequisites | Behavior after delivery | Status |
| --- | --- | --- | --- | --- |
| [A](../task-tracking/projects/TTRACK/readme.md) | Document and configuration contracts, starter layout, entity templates, format guide, and the Python card model: typed fields and links, `ObjectStorage`, comment records, change comparison with entity handlers, and the validator | None | Create and inspect a tracking layout in a Markdown editor. In this repository, `check_task_tracking.py` validates the tracker and `fusitask.py --compare` applies changed cards. | Delivered. The first parser, source patcher, and repository index were replaced by the card model, which writes whole cards. |
| [A.1](../task-tracking/all_epics/EPIC-TTRACK-0004.md) | Draft normalization for dates, derivable fields, and entity references | A: card model and entity handlers | The development driver writes canonical values or reports unresolved draft input at its file and line. | Delivered through `fusitask.py --compare`: bare and bracketed IDs, derived and empty IDs, default task status and assignee, draft placement, and date and period forms in sprint schedules. Custom `date` and `datetime` fields accept the same date forms. |
| [B](../task-tracking/all_epics/EPIC-TTRACK-0005.md) | Run the card comparison and entity handlers from the pre-commit hook, with the client hook installer with `--tracking-root` and a setup guide. Add membership edits from the task side, backlog removal when a task joins an active sprint, and epic cycle and parent checks | A: card model, change comparison, entity handlers, and validator. A.1: draft normalization | Dedicated, submodule, and embedded trackers work through ordinary Git commits. | Delivered. The `pre-commit` and `prepare-commit-msg` hooks, `install-hooks.py`, and the workflow guide ship in `product/git-store/`, and this repository commits through them. `fusitask.py --compare` previews the same changes without committing. |
| [B.1](../task-tracking/all_epics/EPIC-TTRACK-0006.md) | Read configuration: the task workflow and its transitions, custom fields, and project group order. Add logical action and permission evaluation | A: card model and validator. B: pre-commit hook, for the permission check | Configured workflows, sprint groups, and custom fields apply on every commit, and a contributor can check a commit against the grants. | Partly delivered. Commits apply the configured task workflow and its transitions, workflow migrations, custom fields, and project group order. The permission grants are read, but no commit is checked against them yet. |
| C | Prebuilt read-only `index.html` viewer with checkout and tracker selection, live task and comment views, relationship navigation, refresh, and a quick start | A: file-format contract and fixtures | Open a dedicated, submodule, or embedded tracker and navigate its live Markdown data. | Not started |
| D | Read-only Git adapter, tracker prefix mapping, submodule Git directory resolution, loose and packed object access, and task history views | C: browser host and tracker selection | Users can inspect committed task versions in the repository that owns the tracker. | Not started |
| E | Pre-rebase allocation checks, recovery refs, semantic conflict diagnostics, pre-push live-data validation, and contributor workflow guide | B: hooks and candidate models. B.1: transition validation | Contributors can follow the documented native Git workflow, which detects live-data conflicts and preserves inputs. | Partly delivered. `git publish` renumbers unpublished cards whose number is taken and replays unpublished commits through the `pre-commit` hook. The `pre-rebase` and `pre-push` hooks and the recovery refs are not started. |
| F | Trusted SSH actor adapter, bootstrap, receive validator, server package and administration guide, and protected-branch activation | E: validated native Git integration workflow | An operator can provision a shared remote that enforces identity and policy. | Not started |
| G | Closure lookup in Git history, sprint close and reopen in the Python hooks on client and server, and snapshot workflow examples | F: trusted publication and native integration hosts | Close and inspect sprint snapshots with a Markdown editor and Git, including after rebase and publication. | Partly delivered. The `pre-commit` hook closes and reopens sprints. The closure lookup, server checks, and snapshot examples are not started. |
| H | Phase 2 group archive planning, catalogs, chronological revision repair, blocker checks, Python hook integration on client and server, and archive workflow examples | G: historical reads and transition validation | Archive and retrieve grouped entities with a Markdown editor and Git. | Not started |
| I | Browser editing for tasks, comments, and memberships, with write permissions, conflict checks, and save feedback | C: browser host and document views. B: live edit and commit behavior. B.1: permission evaluation. | Save working-tree edits for the regular Git commit workflow. | Not started |
| J | Browser navigation over closed sprints | D: browser historical reads. G: closure history lookup and fixtures. | Open closure-time task versions from a checkout. | Not started |
| K | Phase 2 browser navigation over archive catalogs | D: browser historical reads. H: catalog format and fixtures. | Find and open archived content from a checkout. | Not started |
| L | Browser controls for closure, reopening, and archive requests | I: browser save flow. J and K: lifecycle views and access to their records. | File lifecycle edits from the browser and commit them in the terminal. | Not started |
| M | The optional Claude Code and Codex skill with setup and example prompts. Refresh it for the hook workflow when B and E ship | A: file format and development drivers | Contributors can ask either agent to prepare and show working-tree edits. | Delivered in `product/git-store/skills/task-tracker` and refreshed for the hooks from B. Refresh it again when E ships. |

The Git product can ship ahead of the viewer. The first viewer can be built from the format and fixtures while the hooks are in development. Ship each Git feature with the hooks and server validation it needs, including revision repair for archive catalogs. Use Git-generated fixtures to check browser compatibility, and have older validators reject unsupported lifecycle records.

## Ideas

These ideas come from comparing Fusitask with [Backlog.md](https://github.com/MrLesk/Backlog.md). Each one fits the files-first design in the [technical specification](technical-specification.md). None is scheduled yet.

### 1. Acceptance criteria as a checklist

Add optional reserved task sections for the acceptance criteria and the implementation plan. Write each acceptance criterion as a checklist item, `- [ ]` or `- [x]`.

- **Why:** Tasks already carry `### Implementation`, `### Tests`, and `### Acceptance` headings under `## Description`. As reserved sections they become data. A viewer can show progress such as "3 of 5 criteria met", and the headings stay in place instead of moving under `## Description`.
- **Where:** The format guide, the spec's reserved section table, and `TaskCard.section_structure`, with a section parser for checklist items. This fits the current model work.

### 2. Ready tasks and a dependency graph

Compute a task's readiness and its dependency graph when reading. A task is ready when its status is the first workflow status and every `is blocked by` target is in the final status.

- **Why:** Prerequisites are already stored at both ends. Readiness is a view, not a restriction, so it keeps the rule that prerequisite status does not restrict task status. It answers "what can I start next" for people and agents.
- **Where:** A report from `check_task_tracking.py` or a small read-only command now, then the viewer (milestone C). A prerequisite on a missing task blocks readiness.

### 3. Versioned JSON output

Add a read-only command that prints cards, links, and computed fields such as readiness as JSON with a `schemaVersion`.

- **Why:** Agents using the `task-tracker` skill currently parse Markdown to answer questions such as "what is in this sprint". A stable JSON contract serves agents, scripts, and the viewer's fixtures. Adding fields keeps the version, while removing or changing one needs a new version.
- **Where:** An optional command in the Python package, which the spec allows as an optional CLI.

### 4. Agent instructions written by the installer

Have the hook installer add a short managed block to `AGENTS.md`, and to `CLAUDE.md` when it exists. The block points agents to the `task-tracker` skill and the commit workflow. Rerunning the installer updates only that block.

- **Why:** Agents then find the tracker rules without setup by hand. Backlog.md's `init` does the same.
- **Where:** The [hook installer](../product/git-store/install-hooks.py).

### 5. Questions waiting for a human

Let an agent or contributor record a question on a task without changing its status or assignee. Show open questions in a "needs feedback" list.

- **Why:** Agents working a task need to park a question for a person. Backlog.md models this as questions and answers on the task.
- **Where:** A question flag on comment records, so questions keep their fixed author and creation time, plus a computed list in the validator report and the viewer. This comes after the current comment work.

### Smaller extras

- Ship starter field schemas for priority, labels, and due date in `CONFIG/`. Commits already check custom fields.
- Give the viewer fuzzy search across cards, a board view of each sprint, and a static read-only export.

### Considered and not adopted

These Backlog.md choices conflict with the Fusitask design.

- **Mutating through a CLI and discouraging hand edits.** Fusitask lets people edit the files and lets commit hooks check them.
- **YAML front matter and HTML section markers.** They replace readable Markdown links and the field tables.
- **Optional Git and reading other branches.** Fusitask uses Git history as data and keeps one linear shared branch.
- **Releasing deleted IDs.** Fusitask never reuses IDs, so archive references stay valid.
- **Free-text assignees.** Fusitask assignees name user profiles, which list each person's work.
