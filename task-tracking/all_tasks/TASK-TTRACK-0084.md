# Rename the product to Fusitask and put its mission in the README

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0084 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

The product has four names: T-tracking, `ttrack`, `ttrack-git`, and `gmtt`. Use one, Fusitask, before the first public release. Start the README with what the product is for: people and AI agents work on the same tasks as equals. Show how to put a tracker next to the code, and how to give an agent its own profile.

### Mission

This text replaces everything between the README's title and `## Status`. The title is `# Fusitask`.

```markdown
**Fusitask is a task tracker where people and AI agents are equal collaborators.** Every task is a Markdown file in Git, next to your code. People and agents read the same cards, edit them the same way and pass the same checks, whether they work together or on their own.

- **For AI: everything at once.** An agent opens the files and sees every task, link and comment. There's no API or connector to set up.
- **For people: clear structure, no remote system.** Cards have fields, statuses and sprints. Read, edit and commit them offline in any editor, and share when you're ready.
- **For both: quick to get around.** Related cards link to each other. Edit one side and the commit updates the other.
- **For reports: the history is already there.** Git records who changed each card, what changed and when. Ask an agent "what did we finish each week?", or write a short script. There's no export and no reporting tool to set up.
- **For teams: a small start.** There's no server, database or account, just a Git repository.
```

The tagline, for the GitHub description, is "Fusitask for Git: one task tracker for people and AI agents."
### Names

| Now | After |
| --- | --- |
| T-tracking, in documents, docstrings, and printed text | Fusitask |
| Package `ttrack_git`, its folder `product/git-store/ttrack_git/`, and `ttrack-git` in `pyproject.toml` | `fusitask` |
| `product/git-store/ttrack.py` | `fusitask.py` |
| Output prefix `ttrack: ` | `fusitask: ` |
| Git settings `ttrack.trackingRoot`, `ttrack.previousHooksPath`, and `ttrack.account` | `fusitask.trackingRoot`, `fusitask.previousHooksPath`, and `fusitask.account` |
| Installed hooks in `.git/hooks/ttrack/` | `.git/hooks/fusitask/` |
| `refs/ttrack/recovery/` in `technical-specification.md` | `refs/fusitask/recovery/` |
| `TTRACK_E2E_REPORTS`, `ttrack-e2e`, `ttrack-e2e-reports`, and `ttrack-guides` | `FUSITASK_E2E_REPORTS`, `fusitask-e2e`, `fusitask-e2e-reports`, and `fusitask-guides` |
| `https://github.com/vitekn/gmtt.git` and its folder `gmtt/` | `https://github.com/vitekn/fusitask.git` and `fusitask/` |

These stay: the `TTRACK` project code and its card IDs, the `tracking/` and `task-tracking/` folders, the `task-tracker` skill, `git publish`, and the file format.
### Implementation

1. Apply the table in `product/`, `tests/`, `e2e/`, `guides/`, `.github/`, and the documents at the repository root. In `tests/test_model_types.py`, the lowercase `ttrack` in card IDs is the project code, so keep it.
2. In `README.md`, put in the mission. Add this step to the end of the quick start, after the `git show` example, and say that a tracker also works on its own, in a folder beside the code:

   ```sh
   # In my-tracker: publish it to an empty repository on your Git server.
   git remote add origin <tracker-url>
   git push -u origin master
   # In your code repository: mount it as a submodule.
   git submodule add <tracker-url> task-tracking
   git commit -m "Add task tracker"
   cd task-tracking
   python3 git-store/install-hooks.py --tracking-root tracking --publish
   ```

   Link to "Use it as a submodule" in `product/tracker-repo/README.md` for the other clones.
3. In the starter's `docs/workflows.md`, add "Give your agent a profile" after "Add a comment":
   - Copy `templates/user.md` to `all_users/Claude_Code.md`. A profile ID needs two parts, so `Claude` alone is refused. Assign tasks to it like to a person.
   - An agent that works in your clone signs its draft comments with your account. To sign as itself, it saves with `git -c fusitask.account=Claude_Code publish`. That signs every draft in the commit, so save your own drafts first. An agent with its own clone sets `git config fusitask.account Claude_Code` once.
   - Write the agent's account and this command in the `AGENTS.md` or `CLAUDE.md` of the repository it works in.
4. In the comment rule of `product/git-store/skills/task-tracker/SKILL.md`, tell the agent to sign with its own account when its instructions name one, and with the user's otherwise. Link the new section from "Use the AI skill" in `product/tracker-repo/README.md`, and link the skill and the section from "Documentation" in `README.md`.
5. In the tracker, rename the project card's title to "Fusitask development" and update its commands. Update the old names in the open tasks TASK-TTRACK-0017, 0025, 0030, 0031, and 0032, and the links to moved files in TASK-TTRACK-0004 and 0014. Other cards keep the old names as history.
6. Record the five guides again, as `CONTRIBUTING.md` shows. Their output shows the old prefix, and `comments.tape` types the old setting.
7. Before committing the rename, move this clone to the new names. Do the same once in each other clone that has the hooks:

   ```sh
   git config --rename-section ttrack fusitask
   git config --unset core.hooksPath
   rm -r .git/hooks/ttrack
   python3 product/git-store/install-hooks.py
   ```

   Add `--publish` where the clone uses `git publish`. In a shipped tracker, the script is `git-store/install-hooks.py`.
### Tests

- The unit tests, the end-to-end tests, and the type check pass with only their names changed.
- `git grep -iE 't-tracking|ttrack|gmtt' -- ':!task-tracking'` finds only the `TTRACK` project code.
- A new end-to-end scenario mounts a published tracker with the README's commands, changes a task there, and publishes it.
- Another one assigns a task to `Claude_Code` and publishes a draft comment with `git -c fusitask.account=Claude_Code publish`. The comment is signed Claude Code, and a later draft without `-c` is signed with the clone's account.
### Delivery

Every command, message, setting, and document uses the name Fusitask. Committed cards need no migration, and `CONFIG/code-version` stays the same.
### Notes

- Without step 7, every commit in an installed clone fails with `No module named 'ttrack_git'`. Running the installer alone does not help, because it keeps the old hooks as earlier hooks to run first. No upgrade code is needed, since the product has no public release yet.
- Do TASK-TTRACK-0083 first. It names files by their old paths and edits the same setup steps. The rename does not depend on it.
- Creating the GitHub repository is not part of this task. Check trademarks and domain names for Fusitask before creating it.
## Epics
## Depends on
- relates to [TASK-TTRACK-0083](TASK-TTRACK-0083.md) Read epic lists and link paths without markdown-it-py
- blocks [TASK-TTRACK-0089](TASK-TTRACK-0089.md) Prepare the README for launch
- blocks [TASK-TTRACK-0090](TASK-TTRACK-0090.md) Publish the repository and release 0.1.0
- relates to [TASK-TTRACK-0095](TASK-TTRACK-0095.md) Show how to make reports from the Git history
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
