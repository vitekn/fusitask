import os
from pathlib import Path
from shutil import copyfile, copytree
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from git_directory import GitDirectory

from fusitask.card_changes import CARD_GLOBS, sync_card_changes
from fusitask.validate import validate_cards


_REPO = Path(__file__).resolve().parents[1]
_TRACKER = _REPO / "task-tracking"
_SOURCE = _REPO / "product/git-store/fusitask/src"
_TEMPLATES = _REPO / "product/git-store/starter/templates"
_DATA_DIRECTORIES = ("CONFIG", "all_tasks", "all_epics", "all_sprints", "all_users", "projects", "archive")
_COMMENT = "COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370"


def _fill_template(name: str, destination: Path, **values: str) -> None:
    text = (_TEMPLATES / f"{name}.md").read_text(encoding="utf-8")
    for placeholder, value in values.items():
        text = text.replace("{{" + placeholder + "}}", value)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8")


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=Test", "-c", "user.email=test@example.com", *args],
                   check=True, capture_output=True)


class LiveTrackerTests(unittest.TestCase):
    def test_live_cards_parse_and_name_existing_cards(self):
        count, diagnostics = validate_cards(_TRACKER)
        self.assertEqual(diagnostics, [])
        self.assertEqual(count, len({path for pattern in CARD_GLOBS for path in _TRACKER.glob(pattern)}))

    def test_checker_reports_a_tracker_outside_git_once_without_a_traceback(self):
        with TemporaryDirectory() as directory:
            repo = Path(directory)
            script = repo / "product/git-store/fusitask/src/check_task_tracking.py"
            script.parent.mkdir(parents=True)
            copyfile(_SOURCE / script.name, script)
            tracker = repo / "task-tracking"
            copytree(_REPO / "product/git-store/starter/CONFIG", tracker / "CONFIG")
            for number in (1, 2):
                _fill_template("task", tracker / f"all_tasks/TASK-FOO-000{number}.md", TASK_ID=f"TASK-FOO-000{number}")
            result = subprocess.run([sys.executable, str(script)], env={**os.environ, "PYTHONPATH": str(_SOURCE)},
                                    capture_output=True, text=True)
            self.assertEqual((result.returncode, result.stderr), (1, ""))
            self.assertIn(f"git rev-parse --show-toplevel failed in {tracker.resolve()}: ", result.stdout)
            self.assertTrue(result.stdout.endswith("0 cards, 1 diagnostics\n"), result.stdout)

            # Without a Git program, the checker says so instead of reporting missing cards.
            result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True,
                                    env={**os.environ, "PYTHONPATH": str(_SOURCE), "PATH": directory})
            self.assertEqual((result.returncode, result.stderr), (1, ""))
            self.assertIn("[WinError 2]" if os.name == "nt" else "No such file or directory: 'git'", result.stdout)

    def test_checker_reports_missing_cards_wrong_paths_mismatched_ids_reused_comment_ids_and_list_headings(self):
        with TemporaryDirectory() as directory:
            repo = Path(directory).resolve()
            # Run the checkout-relative script against the temporary tracker.
            script = repo / "product/git-store/fusitask/src/check_task_tracking.py"
            script.parent.mkdir(parents=True)
            copyfile(_SOURCE / script.name, script)
            tracker = repo / "task-tracking"
            copytree(_REPO / "product/git-store/starter/CONFIG", tracker / "CONFIG")
            (tracker / "all_tasks").mkdir(parents=True)
            comment = f"## Comments\n### {_COMMENT}\n\n_**vitek** / 2026-11-19T09:00:00Z_\n"
            (tracker / "all_tasks/TASK-FOO-0001.md").write_text(
                "# First\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | Ana_Silva |\n\n## Epics\n- EPIC-FOO-0001\n" + comment, encoding="utf-8", newline="\n",
            )
            second = tracker / "all_tasks/TASK-FOO-0002.md"
            second.write_text("# Second\n" + comment, encoding="utf-8", newline="\n")
            third = tracker / "all_tasks/TASK-FOO-0003.md"
            # The label names TASK-FOO-0002, but the path leads to TASK-FOO-0001.
            depends_on = "## Depends on\n- blocks [TASK-FOO-0002](TASK-FOO-0001.md) Second\n"
            third.write_text("# Third\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0004 |\n" + depends_on, encoding="utf-8", newline="\n")
            sprint_list = tracker / "projects/FOO/sprints/active.md"
            sprint_list.parent.mkdir(parents=True)
            sprint_list.write_text("# Active\n## Notes\nText\n", encoding="utf-8", newline="\n")
            _git(repo, "init", "-q")

            def check():
                return subprocess.run([sys.executable, str(script)], env={**os.environ, "PYTHONPATH": str(_SOURCE)},
                                      capture_output=True, text=True)

            result = check()
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("mismatches the pattern: an existing card all_epics/EPIC-FOO-0001.md", result.stdout)
            self.assertIn("mismatches the pattern: an existing card all_users/Ana_Silva.md", result.stdout)
            self.assertIn(f"### {_COMMENT}\nmismatches the pattern: a comment ID not already used in "
                          f"{tracker / 'all_tasks/TASK-FOO-0001.md'}", result.stdout)
            self.assertIn("## Notes\nmismatches the pattern: no heading after the title", result.stdout)
            self.assertIn("| FIELD_ID | TASK-FOO-0004 |\nmismatches the pattern: the ID TASK-FOO-0003 from the filename",
                          result.stdout)
            self.assertIn("- blocks [TASK-FOO-0002](TASK-FOO-0001.md) Second\n"
                          "mismatches the pattern: a link path to all_tasks/TASK-FOO-0002.md", result.stdout)
            self.assertTrue(result.stdout.endswith("4 cards, 6 diagnostics\n"))

            (tracker / "all_epics").mkdir()
            (tracker / "all_epics/EPIC-FOO-0001.md").write_text("# Epic\n", encoding="utf-8")
            (tracker / "all_users").mkdir()
            (tracker / "all_users/Ana_Silva.md").write_text("# Ana Silva\n", encoding="utf-8")
            second.write_text(second.read_text(encoding="utf-8").replace("4e7bdaca", "5e7bdaca"), encoding="utf-8")
            sprint_list.write_text("# Active\n", encoding="utf-8")
            third.write_text("# Third\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0003 |\n"
                             + depends_on.replace("(TASK-FOO-0001.md)", "(TASK-FOO-0002.md)"), encoding="utf-8")
            result = check()
            self.assertEqual((result.returncode, result.stdout), (0, "6 cards, 0 diagnostics\n"), result.stderr)

    def test_template_task_can_be_scheduled_in_a_temporary_copy(self):
        with GitDirectory() as directory:
            repo = Path(directory)
            tracker = repo / "task-tracking"
            for name in _DATA_DIRECTORIES:
                if (_TRACKER / name).is_dir():
                    copytree(_TRACKER / name, tracker / name, symlinks=True)
            code = "EXERCISE"
            while (tracker / "projects" / code).exists():
                code += "X"
            task_id, sprint_id = f"TASK-{code}-0001", f"SPRINT-{code}-0001"
            project = tracker / "projects" / code
            task = tracker / f"all_tasks/{task_id}.md"
            sprint = tracker / f"all_sprints/{sprint_id}.md"
            _fill_template("project", project / "readme.md",
                           TITLE="Python core exercise", PROJECT_ID=f"PROJECT-{code}", PROJECT_CODE=code)
            _fill_template("task", task, TITLE="Exercise the tracker", TASK_ID=task_id)
            _fill_template("sprint", sprint, TITLE="Exercise sprint", SPRINT_ID=sprint_id)
            lists = project / "sprints"
            lists.mkdir()
            (lists / "active.md").write_text("# Active\n", encoding="utf-8")
            (lists / "backlog.md").write_text(f"# Backlog\n- {sprint_id}\n", encoding="utf-8")
            (lists / "completed.md").write_text("# Completed\n", encoding="utf-8")
            self.assertEqual(validate_cards(tracker)[1], [])
            _git(repo, "init", "-q")
            _git(repo, "add", ".")
            _git(repo, "commit", "-qm", "Copy the tracker")

            (lists / "backlog.md").write_text("# Backlog\n", encoding="utf-8")
            (lists / "active.md").write_text(f"# Active\n- {sprint_id}\n", encoding="utf-8")
            sprint.write_text(sprint.read_text(encoding="utf-8").replace(
                "### IN_PROGRESS\n", f"### IN_PROGRESS\n- {task_id}\n"), encoding="utf-8")
            with self.assertLogs("fusitask.card_changes", level="INFO"):
                list(sync_card_changes(tracker))

            task_text = task.read_text(encoding="utf-8")
            self.assertIn("| FIELD_STATUS | IN_PROGRESS |\n", task_text)
            self.assertIn(f"### Active\n- [{sprint_id}](../all_sprints/{sprint_id}.md) Exercise sprint [RUNNING]\n",
                          task_text)
            sprint_text = sprint.read_text(encoding="utf-8")
            self.assertIn("| FIELD_STATE | RUNNING |\n", sprint_text)
            self.assertIn("| FIELD_DURATION | P14D |\n", sprint_text)
            self.assertIn(f"### IN_PROGRESS\n- [{task_id}](../all_tasks/{task_id}.md) Exercise the tracker Assignee:[]\n",
                          sprint_text)
            self.assertEqual(validate_cards(tracker)[1], [])
