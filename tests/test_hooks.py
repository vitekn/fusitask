import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


HOOKS = Path(__file__).resolve().parents[1] / "product" / "git-store" / "hooks"
SPRINT_ROW = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task Assignee:[]\n"
TASK = ("# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n| FIELD_ASSIGNEE | |\n| FIELD_STATUS | TODO |\n\n## Description\n"
        "## Epics\n## Depends on\n## Sprints\n### Active\n"
        "- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Sprint [RUNNING]\n### Completed\n### Backlog\n## Comments\n")
SPRINT = ("# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | SPRINT-FOO-0001 |\n| FIELD_STATE | RUNNING |\n"
          "| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n| FIELD_DURATION | P7D |\n| FIELD_END_TIME | 2026-11-30T09:00:00Z |\n"
          "| FIELD_CLOSED_AT | |\n\n## Description\n## Tasks\n### TODO\n" + SPRINT_ROW + "### IN_PROGRESS\n### DONE\n")


class HookTests(unittest.TestCase):
    """Commit through the installed hook scripts in an embedded tracker at task-tracking/."""

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name).resolve() / "repo"
        self.tracker = self.repo / "task-tracking"
        # The hook scripts run "python3" from PATH, so point it at this interpreter. A script also works on Windows.
        bin_dir = Path(directory.name) / "bin"
        bin_dir.mkdir()
        python3 = bin_dir / "python3"
        python3.write_text(f'#!/bin/sh\nexec "{Path(sys.executable).as_posix()}" "$@"\n', encoding="utf-8", newline="\n")
        python3.chmod(0o755)
        self.env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                    "GIT_AUTHOR_NAME": "Ana Silva", "GIT_AUTHOR_EMAIL": "ana@example.com",
                    "GIT_COMMITTER_NAME": "Ana Silva", "GIT_COMMITTER_EMAIL": "ana@example.com"}
        self.repo.mkdir()
        self.git("init", "-q", "-b", "master")
        # The tests compare exact text, also of files that Git writes.
        self.git("config", "core.autocrlf", "false")
        self.git("config", "user.name", "Ana Silva")
        shutil.copytree(HOOKS.parent / "starter" / "CONFIG", self.tracker / "CONFIG")
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK)
        self.write("task-tracking/all_sprints/SPRINT-FOO-0001.md", SPRINT)
        self.write("src/app.py", "print('one')\n")
        self.git("add", ".")
        self.git("commit", "-qm", "Initial")
        self.git("config", "core.hooksPath", str(HOOKS))
        self.git("config", "fusitask.trackingRoot", "task-tracking")

    def git(self, *args, check=True):
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=check, capture_output=True, text=True)

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return path

    def committed(self, name):
        return self.git("show", f"HEAD:{name}").stdout

    def test_the_commit_places_staged_and_untracked_drafts_under_their_new_ids(self):
        self.write("task-tracking/projects/FOO/readme.md", "# FOO\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_SHORTNAME | FOO |\n")
        self.git("add", "-A")
        self.git("commit", "-m", "Project")
        self.write("task-tracking/all_epics/epic.md",
                   "# Epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0000 |\n\n## Tasks\n- TASK-FOO-0001\n")
        self.git("add", "task-tracking/all_epics/epic.md")
        self.write("task-tracking/all_tasks/new.md", "# New task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n")
        commit = self.git("commit", "-m", "Drafts")
        self.assertIn("fusitask: placed epic.md as EPIC-FOO-0001.md", commit.stderr)
        self.assertIn("fusitask: placed new.md as TASK-FOO-0002.md", commit.stderr)
        files = self.git("show", "--name-only", "--format=", "HEAD").stdout.split()
        self.assertEqual(sorted(files), ["task-tracking/all_epics/EPIC-FOO-0001.md",
                                         "task-tracking/all_tasks/TASK-FOO-0001.md",
                                         "task-tracking/all_tasks/TASK-FOO-0002.md",
                                         "task-tracking/projects/FOO/readme.md"])
        # The placed epic is listed in its project.
        self.assertIn("## Epics\n- [EPIC-FOO-0001](../../all_epics/EPIC-FOO-0001.md) Epic\n## Tasks\n"
                      "- [TASK-FOO-0002](../../all_tasks/TASK-FOO-0002.md)\n",
                      self.committed("task-tracking/projects/FOO/readme.md"))
        self.assertIn("| FIELD_ID | TASK-FOO-0002 |", self.committed("task-tracking/all_tasks/TASK-FOO-0002.md"))
        self.assertIn("## Epics\n- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)\n",
                      self.committed("task-tracking/all_tasks/TASK-FOO-0001.md"))
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_a_status_change_commits_the_task_and_its_sprint_row_in_the_new_group(self):
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK.replace("| TODO |", "| DONE |"))
        # The user stages the task. The hook stages the sprint card it rewrote.
        self.git("add", "task-tracking/all_tasks/TASK-FOO-0001.md")
        result = self.git("commit", "-m", "Finish the task")
        self.assertIn("fusitask: applied TASK-FOO-0001", result.stderr)
        self.assertIn("fusitask: updated SPRINT-FOO-0001", result.stderr)
        self.assertNotIn("updated TASK-FOO-0001", result.stderr)
        self.assertIn("### DONE\n" + SPRINT_ROW, self.committed("task-tracking/all_sprints/SPRINT-FOO-0001.md"))
        self.assertIn("| FIELD_STATUS | DONE |", self.committed("task-tracking/all_tasks/TASK-FOO-0001.md"))
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_a_hand_edited_sprint_state_blocks_the_commit_until_its_row_moves(self):
        lists = "task-tracking/projects/FOO/sprints"
        self.write(f"{lists}/active.md", "# Active\n- SPRINT-FOO-0001\n")
        self.write(f"{lists}/completed.md", "# Completed\n")
        self.git("add", "-A")
        self.git("commit", "-m", "Lists")
        head = self.git("rev-parse", "HEAD").stdout
        sprint = self.write("task-tracking/all_sprints/SPRINT-FOO-0001.md", SPRINT.replace("| RUNNING |", "| CLOSED |"))
        result = self.git("commit", "-am", "Close by hand", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"file: {sprint}\nline(s): 7 - 7\n| FIELD_STATE | CLOSED |\nmismatches the pattern: RUNNING, the state of "
                      "projects/FOO/sprints/active.md; to change the state, move the sprint's row to another list", result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout, head)

        self.write(f"{lists}/active.md", "# Active\n")
        self.write(f"{lists}/completed.md", "# Completed\n- SPRINT-FOO-0001\n")
        self.git("commit", "-am", "Close")
        closed = self.committed("task-tracking/all_sprints/SPRINT-FOO-0001.md")
        self.assertIn("| FIELD_STATE | CLOSED |", closed)
        self.assertRegex(closed, r"\| FIELD_CLOSED_AT \| \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z \|")
        self.assertIn("### Active\n### Completed\n- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Sprint [CLOSED]\n"
                      "### Backlog\n", self.committed("task-tracking/all_tasks/TASK-FOO-0001.md"))

    def test_the_hook_stages_only_tracker_data_and_keeps_other_index_entries(self):
        self.write("src/app.py", "print('two')\n")
        self.git("add", "src/app.py")
        self.write("src/app.py", "print('three')\n")
        self.write("src/other.py", "print('unstaged')\n")
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK.replace("| TODO |", "| IN_PROGRESS |"))
        self.git("commit", "-m", "Mixed commit")
        self.assertEqual(self.committed("src/app.py"), "print('two')\n")
        self.assertIn("### IN_PROGRESS\n" + SPRINT_ROW, self.committed("task-tracking/all_sprints/SPRINT-FOO-0001.md"))
        self.assertEqual(self.git("status", "--porcelain").stdout, " M src/app.py\n?? src/other.py\n")

    def test_commit_all_uses_git_s_temporary_index(self):
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK.replace("| TODO |", "| DONE |"))
        self.write("src/app.py", "print('two')\n")
        self.git("commit", "-qam", "Commit all")
        self.assertIn("### DONE\n" + SPRINT_ROW, self.committed("task-tracking/all_sprints/SPRINT-FOO-0001.md"))
        self.assertEqual(self.committed("src/app.py"), "print('two')\n")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def use_linked_worktree(self):
        """Switch the Git and file helpers to a new linked worktree of the repository."""
        linked = self.repo.parent / "linked"
        self.git("worktree", "add", "-q", str(linked))
        self.repo, self.tracker = linked, linked / "task-tracking"

    def test_a_commit_from_a_linked_worktree_moves_a_reassigned_task_between_the_profiles(self):
        link = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task\n"
        profile = "# {0} Reed\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | {0}_Reed |\n\n## Epics\n## Tasks\n"
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK.replace("| FIELD_ASSIGNEE | |", "| FIELD_ASSIGNEE | Bob_Reed |"))
        self.write("task-tracking/all_users/Ann_Reed.md", profile.format("Ann"))
        self.write("task-tracking/all_users/Bob_Reed.md", profile.format("Bob"))
        self.git("add", "-A")
        self.git("commit", "-m", "Assign to Bob")
        self.assertIn(link, self.committed("task-tracking/all_users/Bob_Reed.md"))

        self.use_linked_worktree()
        task = self.tracker / "all_tasks/TASK-FOO-0001.md"
        task.write_text(task.read_text(encoding="utf-8").replace("| Bob_Reed |", "| Ann_Reed |"), encoding="utf-8")
        self.git("commit", "-am", "Reassign to Ann")
        self.assertIn(link, self.committed("task-tracking/all_users/Ann_Reed.md"))
        self.assertNotIn("TASK-FOO-0001", self.committed("task-tracking/all_users/Bob_Reed.md"))
        self.assertIn("Assignee:[Ann_Reed]", self.committed("task-tracking/all_sprints/SPRINT-FOO-0001.md"))
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_a_commit_from_a_linked_worktree_refuses_a_deleted_heading_and_a_changed_id(self):
        self.use_linked_worktree()
        head = self.git("rev-parse", "HEAD").stdout
        for old, new, message in (("## Depends on\n", "", "a '## Depends on' heading, as in the committed card"),
                                  ("| TASK-FOO-0001 |", "| TASK-FOO-0002 |", "| FIELD_ID | TASK-FOO-0002 |")):
            with self.subTest(old=old):
                self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK.replace(old, new))
                result = self.git("commit", "-am", "Refused", check=False)
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stderr)
                self.assertNotIn("--place-files", result.stderr)
                self.assertEqual(self.git("rev-parse", "HEAD").stdout, head)

    def test_a_linked_worktree_with_the_tracker_at_its_root_accepts_a_changed_dependency_role(self):
        self.git("mv", *(f"task-tracking/{name}" for name in ("CONFIG", "all_sprints", "all_tasks")), ".")
        # The committed tracker has no CONFIG at its new root, so the hook cannot read this commit's history.
        self.git("commit", "--no-verify", "-m", "Move the tracker to the Git root")
        self.git("config", "fusitask.trackingRoot", ".")
        self.write("all_tasks/TASK-FOO-0001.md", TASK.replace("## Depends on\n", "## Depends on\n- blocks TASK-FOO-0002\n"))
        self.write("all_tasks/TASK-FOO-0002.md", "# Second\n## Depends on\n- is blocked by TASK-FOO-0001\n")
        self.git("add", "-A")
        self.git("commit", "-m", "Link the tasks")

        self.use_linked_worktree()
        task = self.repo / "all_tasks/TASK-FOO-0001.md"
        task.write_text(task.read_text(encoding="utf-8").replace("- blocks ", "- relates to "), encoding="utf-8")
        self.git("commit", "-am", "Relate the tasks")
        self.assertIn("## Depends on\n- relates to [TASK-FOO-0001](TASK-FOO-0001.md) Task\n",
                      self.committed("all_tasks/TASK-FOO-0002.md"))
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_an_account_passed_on_the_command_line_completes_a_draft_comment(self):
        self.use_linked_worktree()
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK + "\n### COMMENT\n\nReady to start.\n")
        self.git("-c", "fusitask.account=Ana_Silva", "commit", "-am", "Comment")
        self.assertRegex(self.committed("task-tracking/all_tasks/TASK-FOO-0001.md"),
                         r"### COMMENT-[0-9a-f-]{36}\n\n_\*\*Ana Silva\*\* / \S+Z_\n+Ready to start\.\n")

    def test_a_broken_card_blocks_the_commit_and_the_next_commit_applies_the_fix(self):
        self.write("task-tracking/all_tasks/TASK-FOO-0002.md", "# Second\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n")
        self.git("add", "-A")
        self.git("commit", "-m", "Second")
        head = self.git("rev-parse", "HEAD").stdout
        second = self.committed("task-tracking/all_tasks/TASK-FOO-0002.md")
        # A broken new card would stop draft placement before any card is applied, so break a committed one.
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK.replace("| TODO |", "| DONE |"))
        self.write("task-tracking/all_tasks/TASK-FOO-0002.md",
                   second.replace("## Depends on\n", "## Depends on\n- blocks the second task\n"))
        result = self.git("commit", "-am", "Broken", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertRegex(result.stderr, r"TASK-FOO-0002.md\nline\(s\): (\d+) - \1\n- blocks the second task")
        self.assertNotIn("stack:", result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout, head)
        # The task processed before the error stays written.
        sprint = self.tracker / "all_sprints/SPRINT-FOO-0001.md"
        written = sprint.read_bytes()
        self.assertIn(b"### DONE\n" + SPRINT_ROW.encode(), written)

        self.write("task-tracking/all_tasks/TASK-FOO-0002.md", second.replace("| TODO |", "| IN_PROGRESS |"))
        self.git("add", "-A")
        self.git("commit", "-m", "Fixed")
        self.assertEqual(sprint.read_bytes(), written)
        self.assertIn("| FIELD_STATUS | IN_PROGRESS |", self.committed("task-tracking/all_tasks/TASK-FOO-0002.md"))

    def test_a_commit_checks_the_changed_cards_and_fusitask_check_reports_the_others(self):
        broken = "# Second\n## Depends on\n- blocks the second task\n"
        self.write("task-tracking/all_tasks/TASK-FOO-0002.md", broken)
        self.git("add", "-A")
        self.git("commit", "--no-verify", "-m", "Broken without the hooks")
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK.replace("| TODO |", "| DONE |"))
        self.git("commit", "-am", "Finish the task")
        self.assertIn("| FIELD_STATUS | DONE |", self.committed("task-tracking/all_tasks/TASK-FOO-0001.md"))

        check = subprocess.run([sys.executable, str(HOOKS.parent / "fusitask.py"), "--check"], cwd=self.repo, env=self.env,
                               capture_output=True, text=True)
        self.assertEqual(check.returncode, 1, check.stderr)
        self.assertRegex(check.stdout, r"TASK-FOO-0002.md\nline\(s\): (\d+) - \1\n- blocks the second task")
        self.assertTrue(check.stdout.endswith(" diagnostics\n"), check.stdout)
        self.assertEqual(check.stderr, "")

    def test_a_configuration_change_checks_every_card(self):
        self.write("task-tracking/all_tasks/TASK-FOO-0002.md", TASK.replace("TASK-FOO-0001", "TASK-FOO-0002"))
        self.git("add", "-A")
        self.git("commit", "-m", "Second")
        head = self.git("rev-parse", "HEAD").stdout
        self.write("task-tracking/CONFIG/task-fields.md", "# Task fields\n\n## Schema\n\n```json\n"
                   '{"version": 1, "fields": {"FIELD_TEAM": {"type": "string", "required": true}}}\n```\n')
        result = self.git("commit", "-am", "Require a team", check=False)
        self.assertEqual(result.returncode, 1)
        for task in ("TASK-FOO-0001", "TASK-FOO-0002"):
            self.assertRegex(result.stderr, f"{task}.md\nline\\(s\\): .*\n(.|\n)*?a value for the required field FIELD_TEAM")
        self.assertEqual(self.git("rev-parse", "HEAD").stdout, head)

    @unittest.skipIf(os.path.exists(__file__.swapcase()), "the file system ignores case")
    def test_a_profile_that_differs_only_in_case_blocks_the_commit_until_it_is_removed(self):
        self.write("task-tracking/all_users/Ana_Silva.md", "# Ana Silva\n")
        self.git("add", "-A")
        self.git("commit", "-m", "Ana")
        head = self.git("rev-parse", "HEAD").stdout
        # The collision is reported before the profile's other problems and before any card is written.
        profile = "# Ana Silva\n## Tasks\n- TASK-FOO-0009\n"
        second = self.write("task-tracking/all_users/ana_silva.md", profile)
        self.write("src/app.py", "print('two')\n")
        self.git("add", "-A")
        result = self.git("commit", "-m", "Shadow", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("all_users/ana_silva.md: the name differs only in case from all_users/Ana_Silva.md", result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout, head)
        self.assertEqual(second.read_text(encoding="utf-8"), profile)

        second.unlink()
        self.git("commit", "-am", "Fixed")
        self.assertEqual(self.git("ls-files", "task-tracking/all_users").stdout, "task-tracking/all_users/Ana_Silva.md\n")

    def test_the_commit_places_new_profiles_under_capitalized_names(self):
        for source, target, row in (("ana_silva", "Ana_Silva", "| FIELD_ID | ana_silva |\n"),
                                    ("jean-luc_mcDonald_ops_team", "Jean-Luc_McDonald_ops_team", "")):
            with self.subTest(source=source):
                self.write(f"task-tracking/all_users/{source}.md",
                           "# Name\n## Fields\n\n| Name | Value |\n| --- | --- |\n" + row)
                self.git("add", "-A")
                result = self.git("commit", "-m", "Profile")
                self.assertIn(f"fusitask: placed {source}.md as {target}.md\n", result.stderr)
                self.assertIn(f"| FIELD_ID | {target} |\n", self.committed(f"task-tracking/all_users/{target}.md"))
                names = self.git("ls-files", "task-tracking/all_users").stdout
                self.assertNotIn(f"{source}.md", names)
        # A committed profile keeps its name.
        self.assertNotIn("placed", self.git("commit", "--allow-empty", "-m", "Again").stderr)

    def test_commit_all_places_staged_drafts_whose_names_change_only_in_case(self):
        self.write("task-tracking/all_users/ana_silva.md", "# Ana\n")
        self.write("task-tracking/all_tasks/task-foo-0002.md", TASK.split("## Sprints")[0].replace("-0001", "-0000"))
        self.write("src/new.py", "print('new')\n")
        self.git("add", "-A")
        # Comparing an edited card checks out HEAD, which must leave the index of this commit alone.
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK.replace("| TODO |", "| DONE |"))
        self.git("commit", "-qam", "Commit all")
        self.assertEqual(self.git("ls-tree", "-r", "--name-only", "HEAD", "src", "task-tracking/all_tasks",
                                  "task-tracking/all_users").stdout.split(),
                         ["src/app.py", "src/new.py", "task-tracking/all_tasks/TASK-FOO-0001.md",
                          "task-tracking/all_tasks/TASK-FOO-0002.md", "task-tracking/all_users/Ana_Silva.md"])
        self.assertIn("### DONE\n" + SPRINT_ROW, self.committed("task-tracking/all_sprints/SPRINT-FOO-0001.md"))
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_a_commit_of_other_paths_refuses_a_staged_move_of_a_card(self):
        moved = "task-tracking/all_tasks/TASK-FOO-0002.md"
        self.git("mv", "task-tracking/all_tasks/TASK-FOO-0001.md", moved)
        self.write("src/app.py", "print('two')\n")
        result = self.git("commit", "-m", "App", "--", "src/app.py", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("TASK-FOO-0001.md: committed card is missing from its original path", result.stderr)
        self.assertTrue((self.repo / moved).is_file())

    @unittest.skipUnless(os.path.exists(__file__.swapcase()), "the file system does not ignore case")
    def test_a_commit_of_some_paths_refuses_a_staged_draft_whose_name_changes_only_in_case(self):
        text = "# Ana\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | ana_silva |\n"
        profile = self.write("task-tracking/all_users/ana_silva.md", text)
        self.write("src/app.py", "print('two')\n")
        self.git("add", "-A")
        staged = self.git("ls-files", "--stage").stdout
        for path in ("task-tracking", "src/app.py"):
            with self.subTest(path=path):
                result = self.git("commit", "-m", "Some paths", "--", path, check=False)
                self.assertEqual(result.returncode, 1)
                self.assertRegex(result.stderr, "^fusitask: Cannot rename the staged ana_silva.md .* git commit paths, run it without")
                self.assertEqual(os.listdir(profile.parent), ["ana_silva.md"])
                self.assertEqual(profile.read_text(encoding="utf-8"), text)
                self.assertEqual(self.git("ls-files", "--stage").stdout, staged)
        self.git("commit", "-m", "Everything")
        self.assertEqual(self.git("ls-files", "task-tracking/all_users").stdout, "task-tracking/all_users/Ana_Silva.md\n")
        self.assertEqual(self.git("status", "--porcelain").stdout, "")

    def test_a_draft_without_an_id_is_reported_from_its_file_line_without_the_call_stack(self):
        self.write("task-tracking/all_tasks/new.md", "# New task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | {{TASK_ID}} |\n")
        result = self.git("commit", "-am", "Draft", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertRegex(result.stderr, r"^fusitask: file: .*new\.md\nline\(s\): 6 - 6\n")
        self.assertIn("| FIELD_ID | TASK-<PROJECT>-0000 |", result.stderr)
        self.assertNotIn("stack:", result.stderr)

    def test_a_malformed_line_that_starts_with_stack_is_shown(self):
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK + "\n## Depends on\nstack: the first task\n")
        result = self.git("commit", "-am", "Broken", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertRegex(result.stderr, r"TASK-FOO-0001\.md\nline\(s\): (\d+) - \1\nstack: the first task\nmismatches the pattern: ")

    def test_symlinks_submodules_and_unmerged_paths_in_tracker_data_block_the_commit(self):
        link = self.tracker / "all_users/Ana_Silva.md"
        link.parent.mkdir()
        link.symlink_to(self.tracker / "all_tasks/TASK-FOO-0001.md")
        result = self.git("commit", "--allow-empty", "-m", "Symlink", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("task-tracking/all_users/Ana_Silva.md: symlink", result.stderr)
        link.unlink()

        # A staged name that Git would quote is reported once, as written.
        self.git("config", "core.quotePath", "true")
        link = link.with_name("Zoë_Ng.md")
        link.symlink_to(self.tracker / "all_tasks/TASK-FOO-0001.md")
        self.git("add", "-A")
        result = self.git("commit", "-m", "Symlink", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stderr.endswith("before committing:\ntask-tracking/all_users/Zoë_Ng.md: symlink\n"), result.stderr)
        self.git("rm", "-fq", str(link))

        (self.tracker / "projects/FOO/.git").mkdir(parents=True)
        result = self.git("commit", "--allow-empty", "-m", "Submodule", check=False)
        self.assertIn("task-tracking/projects/FOO: submodule", result.stderr)
        (self.tracker / "projects/FOO/.git").rmdir()

        # An index entry at stage 2 is how Git records an unmerged path.
        blob = self.git("hash-object", "-w", "task-tracking/all_tasks/TASK-FOO-0001.md").stdout.strip()
        entries = (f"0 {'0' * 40}\ttask-tracking/all_tasks/TASK-FOO-0001.md\n"
                   f"100644 {blob} 2\ttask-tracking/all_tasks/TASK-FOO-0001.md\n")
        # As text, the lines would end in CRLF on Windows, and Git skips a path that ends in a carriage return.
        subprocess.run(["git", "update-index", "--index-info"], cwd=self.repo, env=self.env, check=True,
                       input=entries.encode())
        # Git itself refuses to commit an unmerged index before its hooks run, so run the hook as Git would.
        result = subprocess.run([sys.executable, HOOKS / "pre-commit"], cwd=self.repo, env=self.env, capture_output=True,
                                text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("task-tracking/all_tasks/TASK-FOO-0001.md: unmerged path", result.stderr)

    def test_a_git_failure_is_reported_with_its_command_and_message(self):
        lock = self.repo / ".git/index.lock"
        lock.touch()
        self.write("task-tracking/all_tasks/TASK-FOO-0001.md", TASK.replace("# Task\n", "# Renamed\n"))
        # Git refuses a locked index before its hooks run, so run the hook as Git would.
        result = subprocess.run([sys.executable, HOOKS / "pre-commit"], cwd=self.repo, env=self.env, capture_output=True,
                                text=True)
        self.assertEqual(result.returncode, 1)
        self.assertRegex(result.stderr, r"fusitask: git add -A -- task-tracking/CONFIG .* failed in .*: .*index\.lock")
        self.assertNotIn("Traceback", result.stderr)

    def test_prepare_commit_msg_supplies_a_message_only_when_the_user_gave_none(self):
        self.write("src/app.py", "print('two')\n")
        self.git("add", "src/app.py")
        # GIT_EDITOR=true accepts the prepared message unchanged.
        subprocess.run(["git", "commit", "-q"], cwd=self.repo, env={**self.env, "GIT_EDITOR": "true"}, check=True)
        self.assertRegex(self.git("log", "-1", "--format=%s").stdout, r"^Ana_Silva-\d{4}-\d{2}-\d{2}\n$")
        self.write("src/app.py", "print('three')\n")
        self.git("commit", "-qam", "Own message")
        self.assertEqual(self.git("log", "-1", "--format=%s").stdout, "Own message\n")

    def test_prepare_commit_msg_ignores_the_diff_that_commit_verbose_adds(self):
        self.git("config", "commit.verbose", "true")
        # The second diff holds a byte that is not UTF-8.
        for content in (b"print('two')\n", b"print('caf\xe9')\n"):
            with self.subTest(content=content):
                (self.repo / "src/app.py").write_bytes(content)
                result = subprocess.run(["git", "commit", "-qa"], cwd=self.repo, env={**self.env, "GIT_EDITOR": "true"},
                                        capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertRegex(self.git("log", "-1", "--format=%B").stdout, r"^Ana_Silva-\d{4}-\d{2}-\d{2}\n+$")

        message = self.write("message", "Own message\n# ------------------------ >8 ------------------------\ndiff --git a/x b/x\n")
        before = message.read_bytes()
        subprocess.run([sys.executable, HOOKS / "prepare-commit-msg", message], cwd=self.repo, env=self.env, check=True)
        self.assertEqual(message.read_bytes(), before)

    def test_without_a_tracking_root_the_hook_explains_the_installer(self):
        self.git("config", "--unset", "fusitask.trackingRoot")
        result = self.git("commit", "--allow-empty", "-m", "No root", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("install-hooks.py --tracking-root", result.stderr)


if __name__ == "__main__":
    unittest.main()
