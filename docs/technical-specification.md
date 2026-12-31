# Fusitask technical specification

Status: updated 2026-12-18 for version 0.1.0. This specification covers both shipped and planned behavior; the Status column in the [roadmap](roadmap.md#milestones) says which milestones are delivered. Product choices marked **confirmed** were agreed during the architecture discussion. The remaining details are defaults, open to review until their milestone ships.

See the [workflow guide](../product/git-store/starter/docs/workflows.md) for the user workflows and the [format guide](../product/git-store/starter/docs/format.md) for example cards.

## 1. Scope and decisions

| Concern | Decision |
| --- | --- |
| Source of truth | One canonical Markdown document per live task. Git stores accepted history. No database or editable task copies per view. |
| Product boundary — confirmed | The Git-backed store defines the Markdown layout and enforces consistency. The optional browser app reads and edits the same checkout through the documented file format. Each can be used independently from the tagged product tree. |
| Browser launch — confirmed | Open `index.html` directly from the prebuilt viewer bundle. A supported browser is sufficient to use the app. |
| Git workflow — confirmed | Contributors use native Git commands for commits, integration, and publication. Configure Python 3 hooks once per clone. Any future project CLI is optional and uses Python 3. |
| Historical browser views — confirmed | Bundle a read-only Git reader. Commit, history rewriting, and network Git operations remain in native Git. |
| Initial hosting — confirmed | Self-hosted Git with trusted receive hooks. Define an adapter boundary for later GitHub, GitLab, and Gitea support. |
| Scale — confirmed | Up to 10,000 live tasks and 10 active contributors per tracking repository. Preserve task numbering beyond 9999. |
| Implementation — confirmed | Python 3 for Git hooks and any CLI. The self-hosted receive hook uses the same Python rules. TypeScript builds the optional browser app into static JavaScript. |
| Comment attribution — confirmed | Check the authenticated pusher. Users publish their own unpublished comment additions, edits, and deletions. Git author names confer no authority. |
| Group archiving — confirmed | Allow a group to retire together, including dependency cycles, when no surviving active reference blocks it. |
| Dependencies | Allow cross-project edges, cycles, and self-dependencies. Prerequisite status does not restrict task status. |
| Delivery scope | Specify architecture, contracts, behavior, and incremental implementation. Application implementation and hosting deployment are separate steps. |

The Git product supports the full lifecycle with a Markdown editor and native Git. The browser product can first ship as a viewer and add editing independently. Additional hosting adapters, remote browser editing, forwarded contributor authentication, and dependency-driven workflow restrictions are deferred.

## 2. Runtime architecture

Paths in the Git store rows are relative to `product/git-store/fusitask/src/`.

| Product and location | Responsibility |
| --- | --- |
| Git store, `fusitask/model/` | Read and write cards. `object_storage.py` loads each entity once by its typed ID. The card classes in `documents/` declare their reserved sections, `fields.py` and `links/` parse rows, and the entity classes in `entities/` edit and write their own card. |
| Git store, `fusitask/sync/` | Apply a change in one card to the other cards it affects: links, sprints, assignees, titles, and lists of new cards. `dispatch.py` chooses the function. |
| Git store, `fusitask/card_changes.py` and `change_observer.py` | Find the cards changed since `HEAD`, compare each with its committed version, pass each change to the card's entity and to `sync/`, and write the results. |
| Git store, `fusitask/validate.py` | Check that the configuration loads, that every card parses, and that its links, assignee, and comment IDs are valid across the tracker. |
| Git store, `fusitask/configuration.py` | Read the `CONFIG/` files and the project sprint settings. `ObjectStorage` loads them for its own checkout, so the historical store reads the committed configuration. |
| Git store, `fusitask/drafts.py` and `create_project.py` | Give new epic, task, and sprint cards their numbers and canonical filenames, give new profiles theirs, and create a project with its sprint lists and backlog sprint. |
| Git store, `fusitask/migration.py` and `code_migration/` | Rewrite cards for a changed task workflow, and migrate a tracker committed at an older [code version](#code-version). |
| Git store, `fusitask/hooks.py` | Run the `pre-commit` and `prepare-commit-msg` client hooks. `pre-commit` also replaces the `git publish` command that an earlier installer saved in the clone's Git config, which a pull cannot update. |
| Git store, `fusitask/publish.py` | Update the branch from `origin`, commit, and push for `git publish`, showing the output of the Git commands it runs. |
| Git store, `fusitask/renumber.py` | Give unpublished cards the next free numbers after the published ones, rewriting the unpublished commits. |
| Git store, `fusitask/upgrade.py` | List the releases in the tags of the remote `template`, and install one in a tracker repository without committing it. |
| Git store, `product/git-store/fusitask.py` | Command line for the tracker of the current checkout, from `fusitask.trackingRoot` or `--tracking-root`. `--compare` applies changed cards without committing, `--place-files` places drafts, `--create-project` creates a project, `--publish` runs `git publish`, and `--upgrade` lists or installs releases. |
| Git store, `check_task_tracking.py` | Development validator for this checkout's tracker. |
| Git store, `fusitask/git.py` | Run every Git command of the Python tools, except those whose output `publish.py` shows: list paths, find changed lines, and check out a commit to read its cards. Planned: read native Git objects, inspect ancestry, manage temporary indexes and recovery refs, build commit rewrite plans. |
| Git store, planned `fusitask/receive.py` | Run the trusted server receive hook with the same Python rules as the client hooks. |
| Browser app, planned `product/viewer/src/documents.ts` and `app.ts` | Read the documented fields and relationships for navigation and forms. Render Markdown and apply minimal edits to working-tree files when editing is available. |
| Browser app, planned `product/viewer/src/directory.ts` and `history.ts` | Read and write through user-granted directory handles. Resolve historical content with a bundled read-only Git reader. |

The integration contract is the versioned Markdown layout, configuration, request files, and Git history. Keep example repositories as fixtures for checking that the browser reads the format as defined by the Git product. The browser can report unreadable files, missing targets, or failed saves. Commit validation, normalization, workflow transitions, and permission decisions belong to the Git product. Saving in the browser means writing to disk. Users commit and get hook diagnostics in their terminal.

The Python reader recognizes headings outside code fences, keeps each row's source line number, and marks the lines that differ from `HEAD`. It writes whole cards: field and relationship rows in canonical form, prose and the text of each comment record as written, and comment records ordered by creation time. The browser uses `mdast-util-from-markdown` for reading and source ranges, a sanitized Markdown renderer, and `isomorphic-git` for Git object reads. It preserves unrelated text when editing a document and keeps its navigation index and unsaved edits in memory.

## 3. Distribution and browser access

### Repository and releases

Develop directly in `product/`. It contains the files users install or open. Keep automated tests in the top-level `tests/` directory and put build, CI, and release tooling in separate top-level development locations. Use the top-level `task-tracking/` checkout to track development and exercise the product on real data.

A versioned Git tag identifies a release commit. Check out that tag and use its `product/` directory. Commit the installable files and run the checks before tagging. A release that includes the viewer must have `product/viewer/index.html` and the prebuilt local assets in the tagged tree. Git store components can ship before the viewer.

### Release contents

| Package | What ships |
| --- | --- |
| Git store | `product/git-store/` contains the Python package, `starter/` layout and templates, the client hook installer, `create-project.py`, `fusitask.py`, the skill, and the server receive hook for shared repositories as those features ship. Each tracker repository commits its own copy of the Git store without `starter/`, so every clone runs the same tool version. |
| Shipping script | `product/ship_product.py [destination]` writes a new tracker repository to an empty or missing folder: the Git store without `starter/` at `git-store/`, the starter at `tracking/`, and the files in `product/tracker-repo/`, a README and a `.gitignore` for Python bytecode. The README sets up the repository and its hooks and mounts it as a submodule in other repositories. |
| Browser | `product/viewer/` contains `index.html`, prebuilt JavaScript and CSS, and a short guide to opening a checkout, viewing history, and saving when editing is available. |
| Documentation | `product/README.md` is the install entry point. The shipped repository README covers setup. The starter's quick start, `docs/workflows.md`, and `docs/format.md` travel with a copied tracker. Component guides cover setup and shared-server administration. |
| Optional AI skill | `product/git-store/skills/task-tracker/SKILL.md` with installation instructions and example prompts for Claude Code and Codex. |

The browser opens any compatible tracking checkout. Users select the viewer version through the release tag and keep their project data in their own Git repository.

### Starter checkout

```text
starter/
├── README.md
├── docs/
│   ├── workflows.md
│   └── format.md
├── CONFIG/
│   ├── code-version
│   ├── repository.md
│   ├── permissions.md
│   ├── task-fields.md
│   ├── epic-fields.md
│   └── project-fields.md
├── templates/
│   ├── project.md
│   ├── epic.md
│   ├── task.md
│   ├── sprint.md
│   └── user.md
├── all_tasks/
│   └── .gitkeep
├── all_epics/
│   └── .gitkeep
├── all_sprints/
│   └── .gitkeep
├── all_users/
│   └── .gitkeep
├── projects/
│   └── .gitkeep
└── archive/
    ├── all_tasks/readme.md
    ├── all_epics/readme.md
    └── projects/readme.md
```

The starter has no live entities and starts with an empty grant list. Reserve `.gitkeep` as a directory marker and exclude it and `templates/` from entity discovery. Create each project's three sprint lists with the project. The three archive catalogs start with only their titles. In phase 2, create a project's sprint catalog on its first archive operation.

Each template is a card in its written form: a title placeholder, `## Fields` with the required fields, and every reserved section in canonical order, empty. Project, epic, and task templates start with an empty `FIELD_ASSIGNEE`, and the project template also has `FIELD_SHORTNAME`. The task starts with `| FIELD_STATUS | TODO |`. The task and epic templates end with a comments section that holds only the `<!-- ### COMMENT -->` template line. The user template has a full-name title placeholder, `FIELD_ID`, and empty `## Epics` and `## Tasks`. The sprint template starts with `| FIELD_STATE | OPEN |`, empty schedule rows, and one heading per task status in the starter's `taskWorkflow`. Adding a sprint to its project's active list starts it. The quick start lists where to copy each template according to section 4, which placeholders to replace, and how to create the first project, its sprint lists, and its first task. The templates remain source examples for users and for file-format fixtures.

### First setup

The **Git root** owns commits and hooks. The **tracking root** contains `CONFIG/`, `all_tasks/`, `all_epics/`, `all_sprints/`, `all_users/`, `projects/`, and `archive/`, as well as any tracker templates and guides. The repository that owns the tracker also commits a copy of `product/git-store/` without `starter/`, at `git-store/`. Its hooks, installer, and scripts run from that copy, so a clone needs nothing else from the release. To upgrade a dedicated repository, run `fusitask.py --upgrade <tag>`, which installs a release of the [template repository](https://github.com/vitekn/fusitask-tracker), and commit the result. For an embedded tracker, replace `git-store/` with the new release's copy in a commit and run the installer again. Choose a layout when setting up a tracker; an organization usually keeps one dedicated tracker repository.

| Layout | First setup | Day-to-day Git workflow |
| --- | --- | --- |
| Dedicated repository | Run `python3 product/ship_product.py <destination>` from the release checkout, then initialize the repository in the destination. Install with `python3 git-store/install-hooks.py --tracking-root tracking --publish` and commit both folders. In each clone, run the same install command. | Commit and push with `git publish`, or commit with `git commit` to choose files or the message. Rebase and push from the tracker repository. |
| Git submodule | Add a dedicated tracker repository with `git submodule add <tracker-url> task-tracking`, or initialize a cloned parent's submodules with `git submodule update --init`. Enter the submodule and install there with `python3 git-store/install-hooks.py --tracking-root tracking --publish`. | Work on a branch inside the submodule and commit and publish there. The parent records the resulting submodule revision in a separate commit. |
| Embedded folder | Ship to an empty folder, then move its `git-store/` and `tracking/` to the Git root of an existing checkout, and add `__pycache__/` to its `.gitignore`. Set `defaultBranch` to the host branch used for shared tracking. Run `python3 git-store/install-hooks.py --tracking-root tracking`, then stage both folders and commit them. | The host repository owns both the project code and tracking files. Its hooks read only the configured tracker for tracking validation. |

Ship one Python 3 installer in `product/git-store/`. Run `python3 git-store/install-hooks.py --tracking-root <path>` from the Git root on Linux and macOS or use `py -3` on Windows. Quote paths containing spaces. Resolve the Git root through Git and interpret the option relative to that root. Validate that the path is contained in that worktree, belongs to the same Git repository, and has a supported `CONFIG/repository.md`. If the path belongs to a submodule, instruct the user to run setup in that submodule. Provision the client hooks in the owning repository's Git directory. Save the normalized relative path as `fusitask.trackingRoot` in its repository-local Git config, and configure `core.hooksPath` there. Support one tracking root per Git repository. A fresh install defaults to `.` when the option is omitted. Repeat installs reuse the configured path unless the user supplies another one. With `--publish`, also set the repository-local alias `publish`, which runs `fusitask.py --publish`: when the `origin` remote is set, it runs `git fetch origin` and moves the branch to new commits of `origin/<branch>` with `git rebase --autostash`, so the hooks apply the uncommitted edits to the published cards and number drafts after them. Unpublished commits are replayed as described in [section 9](#replay-of-unpublished-commits). Then it runs `git add -A`, commits staged changes through the hooks with the message `update from <user.name> at <UTC time>` (`YYYY-MM-DDTHH:MM:SSZ`), and, unless the commit fails, runs `git push origin HEAD` when that remote is set. It refuses a detached `HEAD` and unmerged files, and stops before committing the edits when the fetch or the rebase fails or the edits conflict with the new commits. A rejected push keeps the commit; the user publishes again. The push belongs to this command rather than a `post-commit` hook, which Git also runs for commits replayed by a rebase. A hook cannot do this for plain `git commit`, because Git refuses a commit with nothing staged even after `pre-commit` stages files. An install without the option leaves the alias as it is; this repository and embedded trackers omit it.

Report the installed version and resolved tracking root. Preserve existing hooks through the configured dispatcher or report an installation conflict and retain the current configuration. The installer leaves working-tree files and commits alone. Use the separate server package when shared enforcement is needed. The server operator selects the matching tracking path, protected branch, and initial permissions as described in section 10.

### Contributor instructions and AI skill

- The quick start walks through creating the first project and task from templates, putting the task in a sprint, and reviewing the changes with Git.
- `docs/workflows.md` shows how to find a canonical task, update its fields or comments, manage sprint and epic membership, and record dependencies. It covers reviewing the working tree before committing, understanding hook errors, and using native Git to fetch, rebase, and push. It also shows how to make a report from the Git history. Add close, reopen, archive, and historical lookup examples as those operations ship.
- `docs/format.md` gives the canonical paths, field table syntax, reserved sections, ID and link rules, and examples. The workflow guide and skill refer to this format reference.

Ship one Markdown skill named `task-tracker` for both tools. It reads the checkout's templates, configuration, and guides, then edits canonical files and reports the proposed diff. It covers finding work, creating entities from templates, and updating fields or relationships. The normal Git hooks still handle validation and normalization when a commit is made. Include prompts such as “Create a task in FOO and add it to the active checkout sprint” and “Mark TASK-FOO-0002 done and show the diff.”

Users opt in by copying the shipped `task-tracker` folder into `.claude/skills/` for Claude Code or `.agents/skills/` for Codex at the owning Git root. Both use the same `SKILL.md`. The skill reads `fusitask.trackingRoot` from local Git config or takes the tracking path from the user if hooks are unavailable. It reads the guides relative to that path. [Claude Code skills](https://code.claude.com/docs/en/skills) · [Codex skills](https://learn.chatgpt.com/docs/build-skills)

### Browser access

Ship a classic JavaScript bundle with local styles. Use the directory picker to grant read access for viewing and write access when the user chooses to edit. Browser users need only a supported browser and a compatible checkout. Contributor machines running the hooks need Git, Python 3, and the installed hook package. Any Node.js tooling used to build the viewer stays in its build environment.

Initial browser targets are desktop Chrome and Edge on supported Linux, Windows, and macOS installations. Verify direct launch, directory selection, read access, and permission renewal on each advertised combination. Verify write access when adding editing. Check `isSecureContext` and picker availability, request access from a user action, and explain unsupported or denied access.

For a dedicated tracker repository, select its checkout and its `tracking/` folder. For an embedded tracker, select the host checkout and choose the tracking folder within it. For submodule history, select the parent checkout and choose the submodule. Use the submodule's `.git` file to locate its Git directory, and allow targets only inside the selected directory. The selected tracking folder supplies live Markdown. The owning Git directory supplies history. [Git submodule layout](https://git-scm.com/docs/gitsubmodules)

The initial historical reader supports loose and packed objects in full SHA-1 clones. Report missing objects or inaccessible Git directories. Linked worktrees, Git directories outside the selected directory, alternates, and partial or shallow histories require explicit support later.

Normal indexing enumerates `CONFIG`, `all_tasks`, `all_epics`, `all_sprints`, `all_users`, `projects`, and `archive`, excluding application assets and `.git`. Open documents retain text; the index retains identities, fields, relationship edges, and paths. Read files with bounded concurrency, expose progress/cancellation, and yield between batches. Read full descriptions, render comments, and read Git history on demand. Browser storage may retain preferences and a directory handle when supported, but no authoritative data.

This development checkout uses the embedded layout for its [own project and tasks](../task-tracking/projects/TTRACK/readme.md). The installable starter is the empty tracking layout at `product/git-store/starter/`.

Refresh is explicit after terminal Git operations. Re-read every touched file before saving. The app checks for recognized Git operation/lock state before writing and pauses its own saves during such operations. This is coordination and optimistic conflict detection, not a lock against an unrelated editor or every native filesystem operation.

## 4. Storage and document grammar

The [format guide](../product/git-store/starter/docs/format.md) gives a complete example of each card kind and the authoring rules for fields, sections, and links.

Python classes define the document model. Each card class declares its reserved sections as a nested `section_structure`. A sprint's `## Tasks` is a `HeadingGroups` section: its status groups are the headings written under it, plus the missing workflow values. Typed field, ID, and link classes parse each row and report a mismatch at its source line.

Each entity class normalizes its own card. When a card differs from its committed version, the comparison calls `on_field_changed(old, new, has_history)` for each changed field and `on_links_changed(old, new, section_path)` for each changed relationship section, then `on_title_changed(old, new)` when the title changed, or `on_card_added()` for a new card. The entity logs the change and updates its own card. The functions in `fusitask/sync/` then update it and the related cards they load. For example, a task status change moves the task's row to the matching group in each active sprint. [File changes and saves](#6-file-changes-and-saves)

In phase 1, store every live task directly in `all_tasks/`, including tasks numbered 10000 and above. The canonical paths below and the source paths stored in archive catalogs are relative to the tracking root. Structured links remain relative to their containing document and must resolve within that root. To read a Git tree, prepend the configured tracking prefix to the canonical path when the tracker is embedded. Keep the prefix fixed for a tracker's published history. Relocating a tracker with published history requires a separate migration. `CONFIG/repository.md` stores format settings.

| Entity | Identity and canonical path |
| --- | --- |
| Project | `PROJECT-FOO`; `projects/FOO/readme.md` |
| Epic | `EPIC-FOO-0001`; `all_epics/EPIC-FOO-0001.md` |
| Task | `TASK-FOO-0001`; `all_tasks/TASK-FOO-0001.md` |
| Task 10000 (phase 1) | `TASK-FOO-10000` at `all_tasks/TASK-FOO-10000.md` |
| Sprint | `SPRINT-FOO-0001` at `all_sprints/SPRINT-FOO-0001.md` |
| User profile | `Ana_Silva`; `all_users/Ana_Silva.md` |

**Phase 1 card paths.** Starting with its first Git commit, each card keeps its canonical path, including its filename. Reject a candidate that deletes, moves, or renames a committed card, even when Git reports the move as a deletion and an addition. Report the missing committed path. Before its first commit, a draft card may be discarded or moved to a valid canonical path. Edits to fields, links, and other card contents remain subject to their own rules.

Project codes match `[A-Z][A-Z0-9]*`. Task sequence numbers are positive. Epic sequence numbers also allow zero. Pad both to at least four decimal digits, with no redundant leading zeros beyond that minimum. Allocate task, epic, and sprint numbers independently by kind and project, considering live documents, archive catalogs, and pending local allocations. Do not reuse archived IDs. Published project codes and entity IDs cannot be renamed in the first version.

Place draft files directly in `all_epics/`, `all_tasks/`, or `all_sprints/`. A draft is a file there that `HEAD` lacks, staged or untracked but not ignored. A staged rename of a committed card is not a draft. The `pre-commit` hook places drafts before it applies changed cards, and stages the renames with the tracker data. `fusitask.py --place-files` places them without committing. Placement reads drafts one at a time and stops on a parsing error. A valid numbered filename can supply a missing `FIELD_ID` even when its casing differs. Placement writes the ID in uppercase and the extension as `.md`. For other filenames, add the field under `## Fields` with the project code. Any number works, and `0000` is a placeholder for every kind, although committed task and sprint IDs must be positive. Placement writes the assigned ID into a placeholder row before reading the rest of the draft.

```markdown
## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-FOO-0000 |
```

Replace `FOO` with the project code and rerun. When a draft's ID row is missing, empty, or invalid and its filename gives no ID, or the row holds an invalid ID, placement stops at that row and suggests a row with a `<PROJECT>` placeholder, adding that a missing project is created with `create-project.py`. For each draft, including one with a positive ID, assign the largest existing number for its entity type and project plus one, starting at `0001`. Count live filenames for that type, archived IDs, and earlier placements in this run. Exclude drafts still waiting for placement. Process numbered draft filenames above their project’s initial maximum first, in ascending numeric order, then positive numbers at or below that maximum. Process `0000` placeholders next and arbitrary filenames last. If the filename and parsed ID already match the assigned ID, the card stays in place. Otherwise the command writes the assigned ID and canonical filename using the entity’s reader and normalizer. A filename collision stops placement. Earlier placements are kept if a later draft fails.

Project, task, and epic paths use ASCII letters, digits, hyphens, underscores, and the prescribed dots and slashes. Preserve Unicode in titles and prose. Match canonical path case exactly and reject case-folding collisions, traversal outside the root, absolute structured paths, and symlinked canonical data. Use `/` in relative Markdown destinations and percent-encode filename characters with URL meaning, such as `#` and `%`. Structured link labels use the target ID, except sprint backlinks may use the sprint title.

### Task range folders in phase 2

Phase 2 groups tasks numbered 10000 and above into directories of 10000 numbers each. Compute the directory name as `floor(number / 10000) * 10000`, padded to at least eight digits. For example, `TASK-FOO-10000` moves to `all_tasks/00010000/TASK-FOO-10000.md`. Tasks below 10000 stay directly in `all_tasks/`. When moving existing tasks, preserve their IDs and update live links in the same commit.

### User profiles

Store repository-wide user profiles directly in `all_users/`. Name each file `FirstName_LastName.md` or `FirstName_LastName_suffix.md` when adding optional text, for example `Ana_Silva_platform.md`. Use Unicode letters and numbers, underscores, and hyphens. The full filename stem is the case-sensitive profile ID. Before a profile's first commit, the hook capitalizes each hyphenated part of the first and last name in its filename and in a `FIELD_ID` row that holds the old name. It keeps the other letters and the suffix, so `ana_silva.md` becomes `Ana_Silva.md`. If another profile already has that name in any case, the commit stops and names both files. Start the file with the person's full name as a level-one heading. An optional Markdown description can follow before `## Fields`, `## Epics`, and `## Tasks`, in that order. The three sections may be empty.

A profile's `## Epics` and `## Tasks` lists mirror the epics and tasks assigned to that person. Changing an epic's or task's `FIELD_ASSIGNEE` removes its link from the previous assignee's profile and adds it to the new assignee's profile.

Assignments reference profiles. Comment authorship and Git permissions use the trusted authenticated account ID.

### Sprint storage

In phase 1, keep each sprint card in `all_sprints/`. Change its state in place and update the links in the project’s `sprints/active.md`, `sprints/backlog.md`, and `sprints/completed.md` lists. When a commit adds a sprint that none of its project's lists names, the hook appends it to the list for its `FIELD_STATE`, such as `backlog.md` for `OPEN`. In the membership and assignee rules, “open sprints” includes both backlog and active sprints.

A sprint’s `FIELD_ID` is its numbered ID, such as `SPRINT-FOO-0001`, and matches its filename. The project code in the ID identifies the owner. The title is free text and can change. Keep the ID fixed after the first commit.

#### Legacy sprint folders

Historical revisions can hold sprints in the folders below. Read this layout only to view history; new and live sprints use `all_sprints/`.

| Folder under `projects/<CODE>/sprints/` | State | Filename |
| --- | --- | --- |
| `active/` | `RUNNING` | `<sprintName>.md` |
| `backlog/` | `OPEN` | `<sprintName>.md` |
| `completed/` | `CLOSED` | `YYYYMMDDHHmmss_<sprintName>.md` |

A legacy sprint’s `FIELD_ID` can be any nonempty string without whitespace. For example, `projects/FOO/sprints/active/checkout.md` can have the ID `checkout-pilot`. The enclosing project directory identifies the owner. Find a legacy sprint by its project and base name in `backlog/`, `active/`, or `completed/`, ignoring the completion timestamp and case when matching the name. Completed filenames sort by their zero-padded UTC completion time, with ties sorted by name.

### Document structure

Every project, epic, task, and sprint document starts with a level-one title followed by exactly one required `## Fields` section. Write the fields as a table directly under the heading: the lines `| Name | Value |` and `| --- | --- |`, then one `| FIELD_NAME | value |` row per field, with a blank line before and after the table. The reader also accepts other cell padding and delimiter widths. It checks every nonblank line in `## Fields` through the next section boundary or end of file. Place authored Markdown under a level-two `## Description` heading after `## Fields` and before the relationship sections.

```markdown
# Enable checkout

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-FOO-0002 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |

## Description

Enable checkout for customers in the pilot.
```

Field names match `FIELD_[A-Z][A-Z0-9_]*`. A value occupies one line. Write a `|` inside a value as `\|`, and trim the whitespace around each cell. An omitted optional field and an optional field with an empty cell both count as absent. Reject duplicate fields and malformed field lines. Reject a task, epic, or project row that is neither a built-in field nor declared in its schema in section 5. Sprint and user cards keep the rows they do not model. Preserve LF or CRLF in existing documents. Create new documents as UTF-8 with LF.

| Entity | Field rows in written order | Reserved sections in canonical order |
| --- | --- | --- |
| Task | `FIELD_ID`, `FIELD_ASSIGNEE`, `FIELD_STATUS` | `## Fields`, `## Description`, `## Epics`, `## Depends on`, `## Sprints` (subsections `### Active`, `### Completed`, `### Backlog`), final `## Comments` |
| Epic | `FIELD_ID`, `FIELD_ASSIGNEE` | `## Fields`, `## Description`, `## Linked epics`, `## Tasks`, final `## Comments` |
| Project | `FIELD_ID`, `FIELD_SHORTNAME`, `FIELD_ASSIGNEE` | `## Fields`, `## Description`, `## Epics`, and `## Tasks`, with each new epic or task appended |
| Sprint | `FIELD_ID`, `FIELD_STATE`, `FIELD_START_TIME`, `FIELD_DURATION`, `FIELD_END_TIME`, `FIELD_CLOSED_AT` | `## Fields`, `## Description`, `## Tasks` (one `### <status>` subsection per status) |
| User profile | `FIELD_ID` | `## Fields`, `## Epics`, `## Tasks` |

Writers place the rows a card does not model after the listed fields, in their source order. They write every reserved section in canonical order, including empty ones. A reserved heading is recognized by its name at any level and written at its canonical level. Repeated reserved headings merge into one section. Each custom heading moves with its text, in source order, to the end of `## Description` as a level-three heading. A user profile has no `## Description`, so its custom headings move into the description before `## Fields` as level-two headings. A heading inside a code fence is text.

In canonical documents, each relationship occupies one top-level list item in its designated section. In a task’s `## Depends on` section, the item starts with its relationship role followed by a space. Each item contains one inline Markdown link. Links to tasks include their display title on the same line as `[TASK_ID](PATH) TASK_TITLE`. Allow text, emphasis, and inline code in the title. The ID and path identify the target. A title change leaves existing links valid, and writing the renamed card rewrites the rows that show its title in linked cards: a task's rows in its epics, reciprocal task links, sprints, and assignee profile; a sprint's backlinks in its tasks and its row in the project sprint list; and an epic's named rows in linked epics and its row in its own project's `## Epics`. A sprint task row keeps its assignee marker and position. Every sprint task link ends with the [assignee marker](#sprint-task-assignees). The [draft input rules](#draft-input-validation-and-normalization) allow shorthand before a commit. Sprint task lists can sit under status headings as described below. Allow blank lines. Reject nested relationship lists, except in a project's [`## Epics`](#epic-trees), additional links in a list item, duplicate targets, and unrecognized relationship items. Links elsewhere are navigation.

Projects and epics require `FIELD_ID`. Projects also require `FIELD_SHORTNAME`, which holds the project code, such as `| FIELD_SHORTNAME | FOO |`. Tasks also require `FIELD_STATUS`. Sprints require `FIELD_ID` and `FIELD_STATE` consistent with their project sprint list in section 4. Git history supplies the revision and path for a closed sprint as described in section 8. The model declares these fields and their defaults. Project, epic, and task cards also hold the repository-configured fields of their schemas in section 5. Custom sprint fields are deferred.

Each project, epic, and task requires one `FIELD_ASSIGNEE` row. Use `| FIELD_ASSIGNEE | |` for unassigned work or specify one profile by its exact filename stem, such as `| FIELD_ASSIGNEE | Ana_Silva_platform |`. Resolve that value to `all_users/Ana_Silva_platform.md` in the same candidate. Report a missing profile at the field line. When the row is absent from a draft, normalization can insert the empty row.

Every sprint includes the `FIELD_START_TIME`, `FIELD_DURATION`, and `FIELD_END_TIME` rows in that order. An active sprint supplies a start and either an end or a duration. Write UTC timestamps as `YYYY-MM-DDTHH:MM:SSZ`. An active or scheduled backlog sprint ends after it starts. A duration uses positive whole days, hours, minutes, or seconds in ISO 8601 notation, such as `P14D`, `PT36H`, or `P1DT6H`. Add the duration to the start in UTC to resolve the end. A completed sprint can record equal start and end times with `PT0S`. Backlog cards and older completed cards may have an empty schedule. Every sprint includes `FIELD_CLOSED_AT` immediately after `FIELD_END_TIME`. Leave its value empty in active and backlog sprints.

### Sprint task lists

In phase 1, active and backlog sprint cards use the same `## Tasks` layout. Include one `### <status>` heading for each configured `FIELD_STATUS` value, including empty groups. Each task appears once across the section. In active sprints, use the [sprint's project configuration](#project-sprint-settings) when it sets an order. Otherwise use the order of the repository `taskWorkflow`.

```markdown
## Tasks
### TODO
- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Enable checkout Assignee:[Ana_Silva]
### IN_PROGRESS
### DONE
- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Validate the address Assignee:[]
```

The decoded heading text matches the enum value exactly. Escape Markdown punctuation when needed. An active sprint places each task in the group for its current `FIELD_STATUS`.

The hook accepts a flat active list as working-tree input and generates the status headings before validating the commit.

In a backlog sprint, the user chooses the group and position for each task. Normalization preserves each surviving row’s group and relative order. A completed sprint keeps the task layout and order from closure, including older flat lists.

### Comments

A task's or epic's final `## Comments` section contains records headed `### COMMENT-<UUID>`. Below its heading, each record has an author line between blank lines, such as `_**Ana Silva** / 2026-11-19T09:00:00Z_`, and then its Markdown body. The line holds the account ID, with underscores shown as spaces, and the creation time. Use randomly generated UUIDs and UTC RFC 3339 timestamps ending in `Z`. Comment IDs are unique across the repository. The hook keeps them unique without reading other cards: each record whose ID the card's committed version lacks, including one copied from another card and every record of a new card, gets a new random UUID. It rejects, at the working `## Comments` heading, a committed record that is missing or has another ID, so a committed comment cannot be deleted. Author and creation time are immutable. Body headings use level four or deeper so record boundaries remain unambiguous. Every heading deeper than `## Comments` belongs to the section. Writers keep the text of each comment record exactly as written and order the records by creation time, oldest first; records with the same time keep their written order. Trailing blank lines separate records: reordered records are joined by one blank line.

A draft record is a `### COMMENT` heading followed by its body. Normalization completes it: the heading gets a random UUID, and the author line goes before the body, with the account ID from the contributor's `fusitask.account` Git setting and the plan's reference instant. Without the setting, it reports the draft heading. The setting is a local claim; publication verifies the author against the authenticated pusher.

Before the first record, the section can hold blank lines and the template line `<!-- ### COMMENT -->`, which readers ignore and writers keep. Contributors copy it as a draft heading.

A logical body change, including authored whitespace changes after line-ending normalization, is an edit. Reformatting an unchanged surrounding card, or reordering records by creation time, is not a comment edit. Separate comment additions can combine; competing changes to an existing body require resolution. Moving an existing comment to another card is not supported. The browser's selected comment identity is a local preference; publication verifies it against the authenticated pusher.

## 5. Configuration and permissions

Phase 2 adds the document composition for `CONFIG/repository.md` to the new model. Its `repositoryConfig` declaration will include a `settingsSection` for the `## Settings` heading and its fenced JSON block. Phase 1 reads repository settings using the configuration contract below.

Configuration remains Markdown. Each configuration file has prose plus exactly one designated JSON code block under its reserved heading: `## Settings` in `repository.md`, `## Schema` in each `*-fields.md`, and `## Grants` in `permissions.md`. Reject duplicate/missing blocks, malformed JSON, unknown contract keys, and unsupported versions. JSON avoids introducing another configuration language; prose outside the block remains editable.

Repository settings contain `formatVersion: 1`, `defaultBranch`, such as `"main"`, `taskWorkflow`, `configVersion`, and `migrations`. All five are required. Custom field schemas contain `version: 1` and a `fields` object keyed by field name. Supported types are `string`, `integer`, `boolean`, `date`, `datetime`, and `enum`. A custom field declares `type`, `required`, optional creation `default`, and enum `values` with optional directed `transitions`.

The model always requires `FIELD_STATUS` as a task enum. The required `taskWorkflow` in `CONFIG/repository.md` sets its ordered values, optional creation default, and optional directed transitions. The code has no built-in workflow.

```json
{
  "formatVersion": 1,
  "defaultBranch": "main",
  "taskWorkflow": {
    "values": ["TODO", "IN_PROGRESS", "DONE"],
    "default": "TODO",
    "transitions": {
      "TODO": ["IN_PROGRESS"],
      "IN_PROGRESS": ["TODO", "DONE"],
      "DONE": ["IN_PROGRESS"]
    }
  },
  "configVersion": 1,
  "migrations": []
}
```

The starter's `taskWorkflow` lists `TODO`, `IN_PROGRESS`, and `DONE` in that order, with `TODO` as the creation default and no `transitions`, so every change is allowed. Without a `default`, the creation default is the first value. Enum array order sets the default display and sprint group order. Unchanged values always pass the transition check. Creation requires a valid value and has no predecessor transition. Write defaults into new documents when creating them. Validate existing documents as written. Validate strict decimal integers, literal `true`/`false`, ISO dates, and UTC date-times according to the declared type.

Preserve the model's built-in field types and requiredness. Reject a `FIELD_STATUS` definition in `CONFIG/task-fields.md` like any other reserved field.

`configVersion` is a positive integer, and the `migrations` array keeps every step, such as `{"fromVersion": 1, "toVersion": 2, "taskWorkflow": {"TODO": "BACKLOG", "-": "DONE"}}`. Each step advances by one version, the steps have no gaps, and the last ends at `configVersion`. A step's `taskWorkflow` maps only renamed statuses. A status neither renamed nor in the new values is dropped and maps to the `"-"` target, or to the new default. When a commit raises `configVersion` above the parent's, commit processing composes the steps between them and, before applying changed cards, rewrites the affected task statuses, open and running sprint groups, and project `taskStatusOrder` overrides; completed sprints keep theirs. Such a commit changes no tracker file outside `CONFIG` other than by the migration, so no card change is compared with it. A commit that keeps `configVersion` may add task statuses: the same rewrite gives each open and running sprint and project `taskStatusOrder` the new groups. Renaming or dropping a status needs a raised `configVersion` and a step. Report a tracker file outside `CONFIG` that differs from the parent's card migrated the same way, a dropped or renamed status with an unchanged version, a lower version, a missing step, a rename of a status the parent lacks, or a target the new workflow lacks, at the settings block, before writing any card.

A configuration change and all affected document migrations must validate in the same commit. Evaluate field transitions using the candidate schema and report old and new values. Transition source keys may include retired values for migrations. Targets must be current enum values. Configuration editing and affected entity editing each require their own permission. Historical views load configuration from the revision being viewed.

### Code version

`CONFIG/code-version` holds one whole number: the code version that wrote the tracker's files. A missing file is version 0. The code's own version is the number of its migration steps, each of which takes a tracker from one version to the next. `configVersion` still numbers the task workflow, and `formatVersion` stays 1. Neither selects a code migration.

When the version in `HEAD` is below the code's, the commit is a migration. Run every missing step in order on a checkout of `HEAD`, so a tracker at version 0 reaches version 3 through 1 and 2. Refuse the commit, without writing, when a file in the tracking data directories matches neither `HEAD` nor the result. Product code, guides, and templates can change in the same commit. Refuse a version above the code's.

A step trusts the committed files. It edits their text without entity classes or other model code, so a later model change cannot break it, and a released step is never edited. Version 1 writes fields as a table and a comment's author and creation time as its author line.

### Project sprint settings

An optional `projects/<CODE>/config.md` contains one JSON code block under `## Sprint settings`. Use this shape to set the group order for all active sprints owned by that project, including groups with tasks from other projects.

```json
{"version": 1, "taskStatusOrder": ["IN_PROGRESS", "TODO", "DONE"]}
```

`taskStatusOrder` lists each current `FIELD_STATUS` enum value exactly once. Reject unknown, duplicate, or missing values. Update affected overrides in the same commit when the enum values change.

### Permission grants

Permission grants contain `subject`, `scope`, and an `actions` array. Subjects are stable server-mapped account IDs such as `vitek`, not Git display names. Scopes are `repository` or `project:FOO`; a repository grant applies across projects. Start with allow-only grants and default denial. The action vocabulary is:

- `task.create`, `task.edit`, `task.archive`.
- `epic.create`, `epic.edit`, `epic.membership`, `epic.archive`.
- `project.create`, `project.edit`, `project.archive`.
- `sprint.create`, `sprint.edit`, `sprint.membership`, `sprint.close`, `sprint.reopen`, `sprint.archive`.
- `comment.add`, `comment.edit-own`, `comment.delete-own`.
- Repository-only `config.edit`, `permissions.edit`, and `repository.maintain` for other files tracked at the repository level.

The permissions block has shape `{"version":1,"grants":[{"subject":"vitek","scope":"repository","actions":["task.create","task.edit"]}]}`. Enumerate actions explicitly; no implicit administrator bypass of comment ownership. Scope entity edits to their owning project. Scope membership changes to the owning epic/sprint; generated reciprocal task backlinks do not independently require `task.edit`. Scope task-to-task link changes to the task that stores the link. Cross-project references remain valid if the target exists.

Editing a project sprint setting requires `project.edit` for that project. The authorized change that triggers regrouping covers the resulting active-sprint layout edits. Backlog removals on promotion are membership changes and require `sprint.membership` for each affected backlog sprint.

Classify logical operations before checking permissions: a generated link-destination rewrite counts as unchanged comment content only when the validator proves that it preserves the same target entity and every other authored character. Other body changes still require the original author. An authorized archive removes the live document as a lifecycle operation, not as individual deletion of every comment, because the unchanged final content remains recoverable.

For every commit in a push, the actor's permissions are the intersection of grants at the original accepted shared tip and grants immediately before that commit. Thus a grant introduced in the same push cannot authorize its creation or later operations by that pusher. Revocation can narrow permissions immediately. The first administrator and initial accepted policy are established by the server operator outside contributor publication. Repository permissions control writes; Git readers can read the repository and its history.

## 6. File changes and saves

The Git store applies changed cards one at a time. It lists the cards that differ from `HEAD`, including untracked cards, in path order. For each card, it reads the committed and working versions and compares fields by name and each relationship section as an ordered list of rows. It passes each difference to the change handlers, then writes the card and every card the handlers loaded. The next card is read again from disk, so it sees the earlier writes. Each write renders the whole card. An error stops the run and reports the file and line. Cards already written stay written, so fix the reported problem and run again.

A row counts as edited when Git marks its line as changed or when its section heading was renamed or added. A changed card title leaves the rows unedited. Handlers use this to tell a user edit from an unchanged row, for example to report a one-sided edit of a reciprocal link. Deleting the title or a reserved heading that the committed card has is an error.

Before a browser save, compare each touched file with the version the user opened, then recheck immediately before writing. Write and close each file and update the index from completed writes. Report saved and failed paths and keep unsaved changes for retry. Reload successful files before rebuilding a partial save. An external process can still write between the check and completion, and a batch can fail partway through.

The browser can express a sprint membership edit by writing the sprint's list. The next commit hook completes the reciprocal backlink. Add backlog entries at their intended positions within the chosen status groups. The browser refreshes after the terminal commit to load normalized files. Its working-tree view can contain inconsistencies that Git will report.

Writes are deterministic. A second run before committing succeeds and changes no file. A reciprocal row that already has the expected role, and a sprint row already in its task's status group, agree with the change instead of conflicting with it. Writers keep prose and comment record text as written, and order comment records by creation time.

### Draft input validation and normalization

The local planner accepts shorthand in new or edited fields and relationships in the uncommitted candidate. Parse the Markdown into structured nodes with source ranges. Retain unresolved values and references for normalization while reporting structural errors such as duplicate fields or malformed field rows. Apply the rules below, then reparse the proposed result and run strict canonical validation. A missing required value, unresolved reference, or invalid final relationship blocks the commit and reports the affected file and line. Shared-history validation checks the canonical result.

#### Dates and periods

Apply date forms to editable date and date-time fields, including sprint start and end times, and period forms to `FIELD_DURATION`. Apply them only to rows changed since the parent commit, including the rows of a new card. `FIELD_CLOSED_AT` and comment creation times accept no forms. Capture one UTC reference instant, to the second, per plan. The examples use Monday `2026-11-23T14:20:05Z`.

| Date input | Rule | Example → date-time field |
| --- | --- | --- |
| `today`, `tomorrow`, `yesterday` | The reference date, one day later, or one day earlier | `tomorrow` → `2026-11-24T09:00:00Z` |
| `now` | The reference instant. Date-time fields only. | `2026-11-23T14:20:05Z` |
| `in PERIOD` | The reference plus a period | `in a week` → `2026-11-30T09:00:00Z`. `in 3 hours` → `2026-11-23T17:20:05Z` |
| `PERIOD ago` | The reference minus a period | `2 days ago` → `2026-11-21T09:00:00Z` |
| `WEEKDAY` | The first such day on or after the reference date | `monday` → `2026-11-23T09:00:00Z`. `fri` → `2026-11-27T09:00:00Z` |
| `next WEEKDAY` | The first such day after the reference date | `next monday` → `2026-11-30T09:00:00Z` |
| `DD`, `DD.MM`, `DD.MM.YYYY` | The day in the reference month and year, the day and month in the reference year, or the date as written | `5` → `2026-11-05T09:00:00Z`. `05.12` → `2026-12-05T09:00:00Z` |
| `YYYY-MM-DD` | The date as written | `2026-12-05` → `2026-12-05T09:00:00Z` |
| A form above, then ` HH:MM` | The UTC time on a 24-hour clock. Date-time fields only. | `tomorrow 14:30` → `2026-11-24T14:30:00Z` |

| Period input | Rule | Example → `FIELD_DURATION` |
| --- | --- | --- |
| A count and a unit, or several terms | Whole days, hours, minutes, and seconds, written in canonical ISO 8601 form | `2 weeks` → `P14D`. `36h` → `P1DT12H`. `1w 3d` → `P10D` |
| `a` or `an` and a unit, or a unit alone | One unit | `a week`, `week` → `P7D` |
| Months or years | The days from the resolved `FIELD_START_TIME` to the same time that many months or years later | With the start `2027-01-31`, `1 month` → `P28D` |

| Unit | Words | In a date | In a period |
| --- | --- | --- | --- |
| Minute | `minute`, `minutes`, `min`, `mins` | Date-time fields only, from the reference instant | Minutes |
| Hour | `hour`, `hours`, `h`, `hr`, `hrs` | Date-time fields only, from the reference instant | Hours |
| Day | `day`, `days`, `d` | Calendar days | One day |
| Week | `week`, `weeks`, `w`, `wk`, `wks` | Seven calendar days | Seven days |
| Month | `month`, `months`, `mo` | Calendar months. A day the target month lacks becomes its last day. | Days counted from the start |
| Year | `year`, `years`, `y`, `yr`, `yrs` | Calendar years. 29 February becomes 28 February in a non-leap year. | Days counted from the start |

Trim the value, treat runs of spaces and tabs as one space, and match English words without regard to case. A count is a whole number or `a` or `an`, and a unit without a count means one. A count can be joined to its unit, as in `2w`. Separate terms with spaces, commas, or `and`. Each unit appears at most once, and terms apply from the largest unit to the smallest. A zero count is allowed, and `0 days` writes `PT0S`. Weekdays use their full English names or their first three letters. `DD` and `DD.MM` are day first and can resolve to a past date. A date-only input writes `T09:00:00Z` in a date-time field and `YYYY-MM-DD` in a date field. `now` and periods with hours or minutes keep the reference time. Preserve canonical values and validate sprint schedules after normalization.

Report at the row, naming the expected forms:

- an unknown word;
- the unit `m`, with a hint to write `min` or `mo`;
- a repeated unit;
- a date that does not exist;
- a time outside `00:00`–`23:59`;
- a result outside the years 1–9999;
- hours or minutes in a date field;
- a time after a period with hours or minutes;
- a bare period in a date field, with a hint to write `in` before it or to use `FIELD_DURATION`;
- a bare number in a period field;
- months or years in `FIELD_DURATION` without a start.

An empty or omitted value follows the field's own rules.

#### Derivable fields

A normalizer can fill an empty field value or add an omitted field line when a declared default, effective configuration, or lifecycle rule supplies one valid value. Use a declared creation default for a new entity, such as the effective initial task status. For a missing or empty `FIELD_ID`, or one with the placeholder number `0000`, use the committed identity when the entity is known. Report a committed card's `FIELD_ID` that names another entity at its row, since the file may hold a copy of another card. For a new entity with a path-defined ID, derive it from the canonical path and check for collisions. Preserve explicit values for validation and report conflicts. If a rule supplies no value, report a missing required field and allow an optional field to remain absent. Preserve all three sprint schedule rows during normalization, including empty rows. A draft comment gets its ID, author, and creation time as described in [Comments](#comments).

A new epic, task, or sprint gets its number from [draft placement](#4-storage-and-document-grammar). A draft whose filename gives no ID needs a `FIELD_ID` row with the project code, such as `| FIELD_ID | SPRINT-FOO-0000 |`.

#### Entity references

In designated relationship lists, accept a bare or bracketed entity ID, such as `TASK-FOO-0002` or `[TASK-FOO-0002]`, as the target of a top-level item. In a task’s `## Depends on` section, write the role in its [canonical form](#task-to-task-links) when expanding the shorthand. For example, `clone TASK-FOO-0002` expands to `clones [TASK-FOO-0002](TASK-FOO-0002.md) Enable checkout` for two tasks in the same directory. Titles and names are not looked up, because a mistyped or changed title would only fail. An item without an ID is an error at its row. Write a relative inline Markdown link to the target, using its ID as the label. Keep already-valid links as written. An edited link gets its destination from its label, which repairs a stale path. Report a link to a missing card. The validator also reports a committed link whose path does not lead to the card of its label. Prose, code examples, and links outside designated relationship lists retain their original content.

Resolve derivable identities before resolving references.

### Validate the full commit candidate

Parse the parent and candidate configuration and documents. In phase 1, verify that each parent card is still present at its committed path. In phase 2, identify archive request copies, verify committed source bytes, restore non-request deletions, and resolve identities and reciprocal memberships outside the retiring group. Apply backlog removals and active sprint grouping as described in section 7. Check the proposed final graph, generate catalogs, removals, and historical link rewrites, then parse and validate the complete result. Apply patches only after the full plan validates. Every live entity must have a live owning project outside a valid grouped retirement.

The Git store's `pre-commit` hook validates only the cards that differ from `HEAD` once the changes are applied, together with the sprint lists of a changed sprint's project. Its change handlers and draft placement enforce the rules that span cards, so a commit made through the hooks leaves the unchanged cards valid. With no `HEAD`, or when a file in `CONFIG/` or a project's `config.md` differs, it validates every card. `fusitask.py --check` validates every card on request, for commits that arrive without the hooks.

## 7. Relationships and consistency

| Relationship | Stored owner | Derived inverse | Blocks target retirement while source survives? |
| --- | --- | --- | --- |
| Prerequisite | Both tasks’ `## Depends on` sections | Reciprocal blocked-by and blocks roles | Yes, for a live dependent |
| Duplicate, clone, or related task | Both tasks’ `## Depends on` sections | Reciprocal relationship roles | No; keep historical navigation |
| Epic membership | Epic `## Tasks` and task `## Epics` | Both endpoints are materialized | Yes, for a live epic |
| Epic hierarchy | Parent and child `## Linked epics`, and the nesting of the child's row in its project's `## Epics` | Parent has a bare child link, child has a `has parent` backlink, and the child's row is nested under the parent's when both are listed | Yes, for a live parent epic |
| Open sprint membership | Sprint `## Tasks` and task `## Sprints` | Both endpoints are materialized | Yes, for the surviving open sprint |
| Closed sprint membership | Frozen closure snapshot plus live historical navigation | Historical sprint views | No; preserve historical lookup |
| Task sprint backlink | Task `## Sprints` | Sprint membership | Does not independently block retirement of its sprint |
| Curated project link | Project `## Tasks` or `## Epics` | None | Navigation only; rewrite on retirement |
| Project ownership | Entity ID/project path | Complete project inventory | Live owned entities block project retirement unless included in the group |

### Task-to-task links

Store all four task relationship types in the task’s `## Depends on` section. Each line has the form `- ROLE [TASK_ID](PATH) TASK_TITLE`. The role expresses the relationship from the task containing the line to its target. The meanings follow Jira’s core link types. [Jira work item links](https://support.atlassian.com/jira-software-cloud/docs/map-column-data-to-jira-fields/)

```markdown
## Depends on
- is blocked by [TASK-FOO-0002](TASK-FOO-0002.md) Validate the address
- duplicates [TASK-FOO-0003](TASK-FOO-0003.md) Fix the checkout form
```

Writers spell each role with its Jira phrase. The reader also accepts the listed words anywhere before the link, such as `prerequisite` or `clone`. A row the comparison finds unedited keeps its spelling.

| Role written on the line | Also accepted | Meaning from this task | Reciprocal role on the target |
| --- | --- | --- | --- |
| `is blocked by` | `prerequisite`, `blocked` | Is blocked by the target | `blocks` |
| `blocks` | | Blocks the target | `is blocked by` |
| `duplicates` | `duplicate` | Duplicates the target | `is duplicated by` |
| `is duplicated by` | `duplicated` | Is duplicated by the target | `duplicates` |
| `clones` | `clone` | Was cloned from the target | `is cloned by` |
| `is cloned by` | `cloned` | Is cloned by the target | `clones` |
| `relates to` | `related`, `relates` | Relates to the target | `relates to` |

Edit either end of a relationship. Adding, removing, or changing the role of a link updates its reciprocal row under the linked task’s `## Depends on`. Keep a reciprocal row that already has the expected role. Accept deletion at both ends. Report a conflict when the related row was edited too, or when an edit to an existing link has no related row.

Reject a self-link other than `is blocked by` or `blocks`. Prerequisites can form cycles or point to the same task. A self-prerequisite uses a single row. All four types can cross project boundaries. Link changes leave task status and scheduling as written.

### Epic trees

A parent epic lists direct children as bare relative links under `## Linked epics`. The child records the reciprocal link with the role `has parent`. An epic may also list direct tasks under `## Tasks`. A milestone can be a parent epic with child epics for each area of work. Keep every epic in its canonical file under `all_epics/`. When a commit adds an epic, the hook appends `- [EPIC-FOO-0002](../../all_epics/EPIC-FOO-0002.md) Payments` to its project's `## Epics` unless a line there already names it. The project card's absence skips the step.

A project's `## Epics` can nest each epic's row under its parent's. A list item whose first line names an epic is that epic's row, and its parent is the nearest enclosing epic row, as Markdown renders the list. Rows in code blocks and HTML comments are ignored, and other HTML is read as text. Writing the project card renders each row's first line with its own indentation and bullet, the link, and the epic's current title, and keeps every other line as written. Reject a second row for the same epic, a row whose epic card is missing, and a row whose indentation differs from the column where Markdown nests it: the start of the enclosing item's text, or 0 at the top level. A note that ends the list above an indented row therefore fails at that row, and a change to the nesting always changes a row's text. When `## Linked epics` gives an epic a parent, replaces it, or removes it, the hook moves the epic's row in its own project, with the lines nested in it, to the end of the parent's nested rows. Without a listed parent, the row moves to the top level at the end of the section. A new epic is listed under its parent, and its children move under it. Reject a row that the same change nests under a parent other than the one in the epic's card. When a row of the project's own epic moves under another epic's row, that epic becomes its parent, and when it moves to the top level, it loses its parent; the hook writes `## Linked epics` on both cards. A top-level epic keeps a parent that the list does not show, and removing a row changes no parent. Reject a moved row when the epic's card names a parent other than the previous or the new one, when the epic and its new parent already have another link, or when the new parent closes a cycle, including one through another project's epics. The validator reports, at its row, each row of the project's own epic whose nesting disagrees with the epic cards, as a merge or a commit without the hooks can leave it. The row belongs under the epic's parent when the project lists it, and otherwise at the top level. Rows of other projects' epics are not checked.

Edit epic membership in the epic’s `## Tasks` or the task’s `## Epics` list. Normalization adds or removes the reciprocal link.

An epic can have one parent or be a root. Reject self-links, cycles, and multiple parents among parent–child relationships. Child links can cross projects within the tracking root and leave the child’s ownership unchanged. To move a child, remove the link from its old parent and add it to the new parent in the same change. Apply `epic.membership` to each edited parent. Archiving a parent leaves surviving children available as roots.

Edit one end of an epic link. Adding or removing it adds or removes the reciprocal row under the linked epic's `## Linked epics`. Named links use their inverse roles, such as `blocks` and `is blocked by`. Keep an existing reciprocal row when it already has the expected role. Accept deletion at both ends. Report a conflict when the related row was edited too, or when an edit to an existing link has no related row.

### Sprint membership

For a task/sprint pair, compare semantic membership at both endpoints to the parent commit. If only one endpoint changed, propagate that add/remove. If both changed and agree, keep it. Resolve sprint moves by stable identity, then update destinations. If identity, provenance, or integration intent is ambiguous, reject with the two paths instead of choosing an endpoint. Compare branch changes to the common ancestor during integration; a final tree alone does not preserve both branches' intentions.

Only live task documents need materialized backlinks. A closed sprint list may point to archived catalog entries, but its authoritative membership comes from the last open version in Git history. Reject edits to a closed sprint's logical membership until it is reopened. Closing a sprint does not impose task-state restrictions. Maintain a visited set for every dependency traversal.

### Sprint task assignees

Every entry in a sprint’s `## Tasks` list ends with a space after the task title followed by `Assignee:[USER_ID]` for an assigned task or `Assignee:[]` for an unassigned task.

```markdown
- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Enable checkout Assignee:[Ana_Silva]
- [TASK-FOO-0003](../all_tasks/TASK-FOO-0003.md) Update documentation Assignee:[]
```

A nonempty marker uses the exact profile filename stem from `all_users/`. User IDs exclude square brackets. A row written without a marker, such as `- TASK-FOO-0003`, takes the task's current assignee and is not an assignment edit. Edit the assignment in the live task’s `FIELD_ASSIGNEE` or in a backlog or active sprint row. Clearing the assignment writes an empty task field and `Assignee:[]` on each linked sprint row.

During commit normalization, resolve sprint task links and reconcile membership endpoints first. Before removing promoted backlog entries, compare each open sprint marker and the live task's `FIELD_ASSIGNEE` with their parent values. A new or changed open sprint marker is an assignment edit. If the edits agree, write the task’s `FIELD_ASSIGNEE` and refresh its marker on every active, backlog, and completed sprint card in the current tree. If edits disagree, report the conflicting source lines and block the commit. Generated marker refreshes are part of the logical `task.edit` on the assigned task.

On a completed sprint card, refresh the assignee marker in place and preserve membership, status groups, and row order. The closure snapshot shows the assignee recorded in its Git revision. [Close and reopen a sprint](#close-and-reopen-a-sprint)

### Active and backlog sprint normalization

1. Reconcile membership edits at both endpoints. For a removed row, check the other groups in the working sprint card. If the task is still listed, use that group’s status and keep the backlink. Otherwise clear the backlink and preserve the task’s status. For an added row, check that the task is absent from the other groups, then set the task’s status from the group and ensure the backlink exists. Report a duplicate at the added row. Use the backlog group and position chosen by the user. For a task-only backlink that would add a backlog membership, report that the user must place the entry under a status heading in the sprint card.
2. When a task belongs to any active sprint, remove it from every backlog sprint in the tracking repository and remove the corresponding task backlinks in the same commit. Preserve the group and relative order of the remaining backlog entries. A task can still belong to multiple active sprints.
3. On each commit, normalize the `## Tasks` groups in active sprints using the candidate task statuses and group order. Keep correctly grouped entries in their existing order. Append moved entries to their new group in their prior list order. Append new entries supplied only through task backlinks in task ID order. Patch only active lists that need changes. Backlog and completed lists keep their layout and order when statuses or group order change.

## 8. Lifecycle operations

### Close and reopen a sprint

Adding a sprint to a project list sets its state from that list. Remove its link from the previous list in the same edit. Reject additions that leave the same sprint in two lists. A list removal alone leaves the sprint state as written. Reject a candidate in which the `FIELD_STATE` of a listed sprint differs from its list's state, at that row. A sprint in no list passes. Move member task backlinks to the destination state when the sprint state changes.

Activating a backlog sprint supplies the current UTC time when it needs a start. Keep a supplied end and derive the duration when the end is given. Use `P14D` when both the end and duration are empty. Returning a running sprint to the backlog preserves its schedule.

1. Commit the final task contents and sprint membership using ordinary Git. This final open commit is the parent of the closure commit.
2. Move the sprint link to the project’s completed list. Set `FIELD_STATE` to `CLOSED` and record the current UTC time in `FIELD_CLOSED_AT`. Set the end time from closure and recompute the duration from the start in whole seconds. If the start is missing or after closure, set both schedule timestamps to the closure time and write `PT0S`. Preserve the task groups and order. The browser can request closure once the final open state is committed.
3. The local hook and the server compare the closure candidate with its parent. Locate the sprint by its stable ID and owning project in each tree. Verify the transition from `OPEN` or `RUNNING` to `CLOSED`, membership, and final task contents, allowing the list and backlink changes required by closure.
4. To view a closed sprint at a selected revision, walk back through the owning repository’s single-parent tracking history to the most recent commit where that sprint changed from `OPEN` or `RUNNING` to `CLOSED`. Its parent is the snapshot revision. Find the sprint’s actual path by identity in that parent tree and resolve its task links and configuration in the same tree. Read each document with `git show <parent-revision>:<Git-tree-relative-path>` or the browser Git reader. If the transition or parent tree is unavailable, report which history is missing.
5. Reopening moves the sprint link to the project’s active list, sets its state to `RUNNING`, clears the value of `FIELD_CLOSED_AT`, and rebuilds live memberships using the selected current task identities. Reopening a sprint with `PT0S` gives it the default two-week duration. Require a valid schedule and live members. Report archived members for explicit removal or restoration decisions. A later close establishes a new transition. Viewing an earlier closed revision still finds its corresponding transition.

For a closure recorded under the legacy folder layout, look up the original open path in the parent tree.

### Archive an entity or group

Phase 2 introduces archive catalogs, their entry declarations in the data model, and the workflows that write and read them.

An archive request is a copy at the matching `archive/` path. For an epic, copy `all_epics/EPIC-FOO-0001.md` to `archive/all_epics/EPIC-FOO-0001.md`. A file is a request only if that path corresponds to a currently live canonical entity. Established catalogs are separate paths from request copies.

1. Commit all final live contents first. Request copies must match their live source and the parent commit byte for byte. Reject differing copies with source/request paths rather than guessing which is newer.
2. Discover the complete request group from the copied entity files, including any sprint files in a copied project directory. Include owned tasks and epics only when their own files are copied to their archive request paths.
3. Build the proposed final live graph with the entire group removed. Ignore incoming edges whose sources also retire. Check surviving active blockers using section 7; dependency cycles wholly inside the group are allowed.
4. For each accepted entity, append an immutable catalog entry with ID, title, project, kind, full parent revision, and source path. Remove the live source and request copy in the same normalized commit. The parent revision contains the exact final content.
5. Remove generated live memberships as required and rewrite surviving historical, curated, duplicate, clone, and related task links to catalog anchors. Also patch ordinary Markdown navigation links whose resolved destinations identify the retired entity, preserving their labels and surrounding prose. Links inside code examples remain literal text. Reject active blockers before any rewrite.
6. Stage the catalogs, removals, and link updates together. The server verifies the catalog source against the parent content and rejects incomplete archive commits.

Catalogs are `archive/all_tasks/readme.md`, `archive/all_epics/readme.md`, `archive/projects/readme.md`, and `archive/projects/FOO/sprints/readme.md`. Each entry uses a level-two heading containing only its ID, followed by a field table with `FIELD_NAME`, `FIELD_PROJECT`, `FIELD_KIND`, `FIELD_REVISION`, and `FIELD_PATH`. Use the lowercased ID as the anchor value, as in `#task-foo-0002` or `#sprint-foo-0002`. The browser uses the same heading-anchor rule. Catalog text may describe an entity whose archived body stays in Git.

Direct deletion of a canonical entity without a valid archive request is restored locally from the parent commit and reported. The server rejects a direct deletion lacking its valid lifecycle record. Archiving a project requires all remaining owned tasks, epics, and sprints to be included or retired beforehand. Automated unarchiving is deferred; viewing historical text does not restore an entity.

### Historical browser reads

Obtain the revision and path from the archive catalog for an archived entity, or from the closure transition for a closed sprint. Read the resulting Git blob through `isomorphic-git.readBlob` using the owning Git directory and a Git-tree-relative path. In an embedded tracker, a catalog path such as `all_tasks/TASK-FOO-0002.md` becomes `task-tracking/all_tasks/TASK-FOO-0002.md` for Git. A submodule uses its own object store and an empty prefix. The equivalent terminal command is `git show <revision>:<Git-tree-relative-path>` inside the owning repository. Resolve links in historical content against the same revision. For an archived closed sprint, start the closure lookup at the archive entry’s source revision. The browser adapter reads the owning Git directory within the user-selected directory and keeps historical content read-only. Cache on demand by object store and object ID. On a concurrent repack, retry once with refreshed metadata, then report failure. [Read Git blobs](https://isomorphic-git.org/docs/en/readBlob)

## 9. Native Git and client hooks

The installer sets `core.hooksPath` and `fusitask.trackingRoot` in the owning repository's local Git config. Each hook resolves the tracking root from this setting. Use native Git commands for day-to-day work. The examples use `main` as the configured shared branch.

```text
git commit
git fetch origin
git rebase origin/main
git push origin HEAD:main
```

Resolve text conflicts with Git/editor tooling and semantic diagnostics. Keep a clean tracking working tree for integration. Commits admitted to the shared branch form a linear history; local merge commits must be flattened before publication.

`pre-commit` and `prepare-commit-msg` ship today. `pre-rebase` and `pre-push` arrive with milestone E, and `post-rewrite` with milestone H.

| Hook | Integration responsibility |
| --- | --- |
| `pre-commit` | Read `HEAD`, index, and working tree. Build the candidate from the current index and tracking-root changes. Reject unmerged tracked data and phase 1 card deletions or moves. Apply the archive rules for phase 2. Apply the changed cards one at a time as described in [section 6](#6-file-changes-and-saves), then check the cards that differ from `HEAD`, or every card when there is no `HEAD` or a file in `CONFIG/` or a project's `config.md` differs, and stage tracking-root changes. When `HEAD` holds the tracker at an older [code version](#code-version), only migrate it and stage the result: place no drafts, compare no cards, and leave validation to the next commit. |
| `prepare-commit-msg` | Supply `<user>-<date>` only when the user supplied no message; preserve explicit messages. |
| `pre-rebase` | Preserve original local/upstream tips and merge base under `refs/fusitask/recovery/<run>/`; inspect independent ID allocations and archive catalog references before replay can omit equivalent additions. Stop and report unresolved semantic collisions. |
| `post-rewrite` | Consume Git's old/new object mapping after rebase or amend; repair unpublished revision references with the procedure below, or leave a precise pending-repair diagnostic. |
| `pre-push` | Validate every proposed commit against the fetched accepted base; reject unresolved collisions, incomplete normalization, unresolvable closure history or archive references, and pending repairs. Do not fetch, rebase, or silently push other refs. |

Git launches the installed Python hook entry points and displays their diagnostics in the terminal. Resolve the Python interpreter during setup and verify invocation through native Git on supported platforms. Automatic staging covers the tracking data directories listed in section 3, including unstaged tracking edits. It can replace partial staging there. Source, templates, and documentation outside those data directories follow ordinary Git staging and retain their index entries. Reject symlinks, Git submodules, and unmerged paths within the canonical data directories. A tracking repository mounted as a submodule is handled by its own hooks. Literal conflict-marker examples inside authored code blocks remain prose. [Git hook configuration](https://git-scm.com/docs/git-config#Documentation/git-config.txt-corehooksPath)

The hook writes each card as soon as it applies that card's changes. An error aborts the commit, reports the file and line, and leaves the cards already written in the working tree. After a fix, the next commit runs the hook again. Cards it already wrote compare as agreement and do not change. The server never repairs submitted commits.

### Replay of unpublished commits

Git does not run `pre-commit` for the commits a rebase replays. `git publish` therefore passes `fusitask.py --recommit <upstream>` to `git rebase` as its `--exec` command. After each replayed commit, it runs `git reset --soft HEAD^` and `git commit --allow-empty -C ORIG_HEAD`, so the hook compares the commit with its new parent and checks its cards, and the commit keeps its message, author, and date. It leaves a `HEAD` that upstream contains, which Git produces when it drops a commit that is already published. When the hook refuses, the changes stay staged on the parent and the commit stays in `ORIG_HEAD`. The user fixes the card and runs `git publish` again, or aborts the rebase.

Git's own state is enough for `git publish` to finish an earlier stop, so it saves none. A rebase in progress is its own when the steps in `rebase-merge/` include `--recommit`. It stages the fixes with `git add -u`, commits a refused commit again when `HEAD` is the parent of `ORIG_HEAD`, and runs `git rebase --continue`. When the rebase finished but the uncommitted edits conflict, Git keeps a copy of them in a stash entry labeled `autostash`. `git publish` drops this entry once the conflicts are resolved, provided it holds the same version of each unmerged file. It refuses a file with conflict markers, and one that was deleted on one side, is binary, or is missing until the user runs `git add` or `git rm`. A merge or rebase that the user started stays theirs to finish.

Each commit is compared with its own parent. Comparing all of them with upstream at once would refuse valid steps, such as two status changes that the workflow allows only one after the other. A rebase run by hand skips this, so `fusitask.py --check` covers it.

### Concurrent IDs

Two people who each add a task, epic, or sprint take the same next number. The published card keeps it. Before it rebases, `git publish` gives the cards that the unpublished commits add the numbers after the highest live or archived one upstream, for each project and kind, in their current order. The hook numbers new cards the same way, so it keeps these numbers during the replay. Numbers that are already right stay. Two cards with the same path and content count as one card.

The number did not exist at the common ancestor, so each mention of it in an unpublished commit names the unpublished card. `fusitask/renumber.py` rewrites every commit since the common ancestor in a temporary index, keeping its message, author, date, and parents, and moves the branch to the result. In the tracker files that a commit changes, it:

- Moves each renumbered card to its new path.
- Replaces the old ID wherever it stands as a whole ID, including in link paths and prose.
- Removes the new cards' rows from the project card and the sprint lists, where they would conflict with the rows of the published cards. An epic row nested under a removed row returns to its place at the common ancestor. During the replay, the hook adds and nests the rows again from the cards, and `--recommit` moves the row of a new sprint to the list for its state.

The uncommitted edits are committed first when a card is renumbered, because they can name it, and when an uncommitted card has the path of a published one. They are also committed first when there are unpublished commits and untracked tracker files, which the hook would otherwise add to the first replayed commit.

A rebase run by hand stops at the conflict between the two cards. Commit messages keep the old number.

### Revision repair after rebase or amend

Archive catalog entries reference earlier commits, so their stored references can be repaired in chronological order. After a rebase or amend, resolve closed sprints from the transitions and parent trees in the rewritten history.

1. Retain recovery refs and the Git rewrite map. For amend, create a recovery ref for the old input when `post-rewrite` receives it. Freeze the expected rewritten branch tip and verify the tracked working tree/index match it before automatic repair.
2. Traverse the unpublished rewritten commit sequence oldest first. Map each old source revision through Git's rewrite map and any already repaired predecessor. Rewrite only the archive catalog revision fields and affected recorded paths whose provenance is established.
3. Build corrected trees/commits using a temporary Git index and native object plumbing, preserving author/message and recording appropriate committer metadata. Once a commit changes, recreate its unpublished descendants with the corrected parent IDs. Preserve accepted shared ancestors unchanged.
4. Validate the complete replacement sequence. Update the local branch using an expected-old-value ref update, then synchronize the affected index/working-tree metadata only while their expected state still matches. Keep both original and rewritten recovery refs until the operation succeeds. A filesystem failure is recoverable and must block push; ref/index/worktree replacement is not one atomic transaction.
5. If a referenced commit disappeared, correspondence is ambiguous, or the checkout became dirty, do not select a nearby commit by guesswork. Retain the recovery inputs and explain the commits/paths requiring repair. Users may restore the saved tip and rerun native `git rebase --reapply-cherry-picks --empty=keep origin/main` to preserve the source commits referenced by archive catalogs, then resolve normally.

Prevent recursive repair when the repair itself creates commits. `post-rewrite` is a repair/diagnostic hook, not a way to roll back the Git command's exit status. `pre-push` therefore repeats the semantic checks. If a late repair changes a tip already selected by `git push`, abort that push and require a normal retry with the repaired tip. Never force-push the shared branch.

## 10. Trusted server enforcement

The first deployment is a bare repository with a server-owned Python 3 `pre-receive` validator and authentication adapter. The operator configures a protected branch, a matching tracking prefix, the account mapping, and bootstrap settings outside contributor-controlled content. For an embedded tracker on an established branch, the operator validates and admits the initial tracking snapshot and policy as the baseline. Existing history stays intact. For a submodule, enforce tracking rules on the submodule's remote. Treat incoming trees as data.

The authentication adapter provides a stable `repositoryId` and `actorId`. For the initial SSH deployment, a server-controlled authorized-key/forced-command mapping binds each connection to its account and an allowlisted Git repository operation. Client fields, environment claims, Git author/committer names, and push options cannot select the actor.

`validatePublication({repositoryId, trackingRoot, actorId, oldOid, newOid, objectReader})` returns diagnostics and admits no state by itself. The receive adapter:

1. Applies the tracking validator to the operator's protected ref, initially `refs/heads/main`. Reject deletion and non-fast-forward replacement of that ref. Dedicated and submodule remotes reject unconfigured publication refs. In an embedded setup, other refs follow the host's rules. Only the protected ref advances accepted tracking history.
2. Enumerates newly admitted commits in order and requires one parent per non-bootstrap commit. Reads quarantined incoming objects through native Git's provided environment.
3. Validates each parent/candidate transition: schemas, IDs, normalized relationships, archive entries, sprint closure transitions, comments, and logical permissions. Verify archive references against reachable ancestors and sprint closure against the parent tree. Read configuration at the corresponding revision.
4. Checks comment additions against the pusher's account, and edits/deletions against both that account and the immutable existing author. Other authors' unchanged existing comments remain valid. Forwarding an unpublished colleague's comment operation is rejected.
5. Applies the original-policy authorization ceiling and per-commit revocations from section 5. Rejects a same-push privilege grant used for a later operation.
6. Rejects the receive before reference updates if any check fails, reporting commit, paths, entity IDs, denied action or old/new field values. Native Git's expected-old ref update rejects a competing stale publication; the client fetches/rebases/retries.

The accepted branch does not move on a rejected receive. Network or permission failure leaves local commits intact. Full clones retain every published snapshot because referenced revisions are ancestors and the protected branch cannot be rewritten or deleted.

Future adapters must provide trusted actor identity, old/new candidate history, and a gate that prevents admission before this same validator succeeds. Support for a particular hosted product/tier requires verifying those capabilities; an ordinary post-publication CI check does not satisfy the contract.

## 11. Incremental implementation and integration

The milestones, their prerequisites, and their status are in the [roadmap](roadmap.md#milestones).

## 12. Acceptance and failure behavior

| Scenario | Required observable outcome |
| --- | --- |
| Commit a task status change from the app or an editor | Both edit the same task file. The hook moves its entry in each affected active sprint to the new status group. Backlog, completed sprint, and epic lists stay as written. |
| Ship a tracker repository with `ship_product.py`, then set up a fresh clone | The installer handles both checkouts from the repository's own `git-store/` copy. The shipped repository commits cleanly, and Git invokes the installed hooks for subsequent edits without a separate release checkout. |
| Install from inside a tracking submodule | The submodule uses its own Git config and hooks. A commit inside it validates the tracker. A parent commit records the submodule revision separately. |
| Re-run setup in a checkout with existing hooks | A repeated install is safe. Existing hooks still run, or setup reports the conflict and keeps the current hook configuration. |
| Copy and fill the templates | The hook validates each completed entity at its canonical path. Template files and directory markers are excluded from entity discovery. |
| Follow the workflow guide or use the optional skill | Create a task from its template and add it to a sprint. In Claude Code and Codex, the skill prepares edits the user can inspect with `git diff`. The regular commit hook applies the same rules in all cases. |
| Work in a checkout using a Markdown editor and native Git commands | The Python hooks validate, normalize, and report errors in the terminal without a separate CLI or browser. |
| Install with `--tracking-root task-tracking` and commit in the host checkout | The hook discovers and stages tracking edits under the configured prefix. It preserves existing staged source entries. Unstaged product code stays in the working tree. |
| Read a historical task in an embedded tracker or submodule | The embedded reader prefixes the canonical path in the host tree. The submodule reader uses the submodule's object store and unprefixed path. Both return the same blob as native Git. |
| Open the distributed viewer on a browser-only machine | The prebuilt bundle reads a compatible checkout with user-granted directory access. |
| Read a document's `## Fields` section | Parse the field table, including values containing escaped pipes. Add a missing section to a new card when its rows can be derived. Reject a second field table, a missing table header, and the removal of the section from a committed card. |
| Set or clear an assignee on a task, epic, or project | Match a populated field to one user profile by filename stem. Keep an explicit empty field when unassigned. Report a missing profile at the assignee field. |
| Set or clear a task assignee from the task card or from a backlog or active sprint row | Write the assignment to the task and refresh its markers on current active, backlog, and completed sprint cards. Clearing uses `Assignee:[]`. The Git closure snapshot shows the original assignment. Report competing edits at each source line. |
| Commit draft dates and periods, missing derivable fields, and IDs in relationship lists | Resolve date and period forms against one UTC reference instant, infer fields with explicit rules, and write canonical relative links from IDs. Validate the normalized candidate before writing. Report missing required values and unresolved references at the source line. |
| Edit prose containing reserved words or links in code fences | Unrelated text remains byte-preserved; code examples do not create relationships. |
| Edit sprint membership | Commit normalization agrees at both endpoints. A new backlog membership needs a status group and a position within it. Ambiguous edits report affected paths. |
| Link a milestone epic to child epics and direct tasks | The index resolves both kinds of link and derives each child's parent. Report cycles or competing parents at the offending link. |
| Set a project status order and change the repository enum order | Active sprints in that project use its override. Other projects use the repository order unless they have their own override. Invalid overrides prevent the commit. |
| Add a backlog task to an active sprint | The hook removes all backlog entries and corresponding backlinks in the same commit. Remaining backlog entries retain their user-defined order. |
| Concurrent external edit or interrupted save | Detect a changed input before overwriting where observable; retain unsaved edits and list each completed/failed write. Do not promise race-free multi-file atomicity. |
| Schema adds a required field | Reject until every affected live entity has a valid value in the same candidate. |
| Disallowed field transition | Report entity, field, and old/new values. |
| Concurrent identical task, epic, or sprint ID allocations | Detect before replay; retain the published entity and renumber the unpublished one with its references. |
| Dependency cycle within an archive group | Accept if no surviving active source blocks any member. |
| Live task depends on an archive candidate | Reject with the dependent task path; do not rewrite the prerequisite into a historical edge. |
| Live task links to an archive candidate as a duplicate, clone, or related task | Preserve the relationship by rewriting its destination to the archive catalog after checking active blockers. |
| Archive with uncommitted final content | Reject and require committing the final source before archive normalization. |
| Close sprint, edit task later, archive it later | Historical browser view shows closure-time membership/status; catalog view shows final archived content. |
| Rebase changes local commit IDs | Closed sprints resolve from the rewritten closure transitions. Repair affected unpublished archive references and descendants, or block publication with recoverable inputs and exact diagnostics. |
| Git has packed historical objects | Browser reads the same task content as native `git show <revision>:<path>`. |
| Comment body changed by another pusher | Reject regardless of claimed Git/Markdown author or ordinary task-edit permission. |
| User grants themselves permission then uses it in the same push | Reject; no shared ref update. |
| Concurrent publication advances main | Stale push fails; normal fetch/rebase/push remains usable without a required wrapper. |
| Hook bypassed locally | Server still rejects the invalid candidate. |

Where practical, exercise the same feature with two kinds of data:

- **Synthetic data (read/write).** Use disposable fixtures or temporary repositories for edits, normalization, commits, rebases, and failure cases. A temporary copy of real data can serve as a writable fixture when its shape matters.
- **Real data (read-only).** Use this repo's `task-tracking/` checkout to exercise reading, parsing, validation, navigation, and historical lookup as those features become available. Keep the live files and Git state untouched.

Use focused unit tests for parsing/planning, temporary real Git repositories for hook/rebase/receive behavior, and browser tests for directory permissions and saves. Include packed-object history and actual direct-file launches; serving the app over HTTP alone does not validate the launch requirement. No tests of document wording or CI pipeline changes are part of this specification.

Proposed performance acceptance uses a documented 10,000-task fixture with 5 KiB average task files, relationships, and a few hundred project/epic/sprint documents on an SSD reference machine with at least 16 GiB RAM. Target cold indexing within 10 seconds, indexed filtering within 200 ms, and opening an already indexed 5 KiB task or saving a one-task edit within 500 ms, excluding permission dialogs. Record the reference machine/browser and measured results; these are implementation targets, not verified performance. Benchmark historical reads separately with a packed 100 MiB Git fixture; fail clearly on missing objects and retain UI responsiveness during longer reads.

## 13. Sources and implementation gates

- [Chrome File System Access documentation](https://developer.chrome.com/docs/capabilities/web-apis/file-system-access) documents user-granted directory access. [W3C Secure Contexts](https://www.w3.org/TR/secure-contexts/) treats file URLs as potentially trustworthy but permits stricter browser behavior. Actual direct-file access remains a release gate.
- [remark documentation](https://github.com/remarkjs/remark) describes Markdown syntax-tree parsing. [rehype-sanitize](https://github.com/rehypejs/rehype-sanitize) documents the sanitization boundary for rendered content.
- [isomorphic-git filesystem contract](https://isomorphic-git.org/docs/en/fs) and [readBlob](https://isomorphic-git.org/docs/en/readBlob) support custom filesystem-backed browser object reads. The directory-handle adapter and packed-object behavior still require implementation verification.
- [Git hooks](https://git-scm.com/docs/githooks) defines hook timing and the `post-rewrite` map. [Git rebase](https://git-scm.com/docs/git-rebase) defines replay and commit-preservation options. A temporary Git 2.34.1 probe verified that `post-rewrite` sees the rebased branch and clean index, receives source/replayed object mappings, and can persist a repaired tip. This does not verify the full chronological repair algorithm, conflict handling, or crash recovery; those remain implementation acceptance gates.
- [Git receive-pack](https://git-scm.com/docs/git-receive-pack) describes receive-time quarantine. Trusted authentication and policy evaluation are Fusitask server responsibilities.
