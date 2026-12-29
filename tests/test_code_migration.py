import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from git_directory import TrackerDirectory

from fusitask import code_migration
from fusitask.card_changes import sync_card_changes
from fusitask.code_migration import CODE_VERSION, migrate_code_version, migration0_1
from fusitask.hooks import pre_commit
from fusitask.validate import validate_cards

GIT_STORE = Path(__file__).resolve().parents[1] / "product" / "git-store"
FIRST, SECOND = "COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370", "COMMENT-0b6f1c2e-5d4a-4f3b-9e8d-7c6b5a4f3e2d"
FENCE = f"```markdown\n## Fields\n{{FIELD_ID}}:{{TASK-FOO-0009}}\n## Comments\n### {FIRST}\n{{FIELD_AUTHOR}}:{{x}}\n```\n"
TAIL = "## Epics\n## Depends on\n## Sprints\n### Active\n### Completed\n### Backlog\n## Comments\n<!-- ### COMMENT -->\n"
OLD_TASK = (
    "# Task\n\n## Fields\n{FIELD_ID}:{TASK-FOO-0001}\n[FIELD_ASSIGNEE]: []\nfield_status: TODO\n{FIELD_NOTE}:{a|b: c}\n"
    f"## Description\n{FENCE}" + TAIL
    + f"### {FIRST}\n\n{{FIELD_AUTHOR}}: {{Ana_Silva}}\n{{FIELD_CREATED_AT}}: {{2026-11-19T09:00:00Z}}\n\nBody: {{kept}}.\n"
    f"#### Details\n{FENCE}### {SECOND}\n{{FIELD_CREATED_AT}}:{{2026-11-20T09:00:00Z}}\n{{FIELD_AUTHOR}}:{{ana}}\n"
)
NEW_TASK = (
    "# Task\n\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n| FIELD_ASSIGNEE | |\n"
    "| FIELD_STATUS | TODO |\n| FIELD_NOTE | a\\|b: c |\n\n"
    f"## Description\n{FENCE}" + TAIL
    + f"### {FIRST}\n\n_**Ana Silva** / 2026-11-19T09:00:00Z_\n\nBody: {{kept}}.\n"
    f"#### Details\n{FENCE}### {SECOND}\n\n_**ana** / 2026-11-20T09:00:00Z_\n"
)


class MigrationStepTests(unittest.TestCase):
    def test_version_1_converts_field_rows_and_comments_and_nothing_else(self):
        for ending in ("\n", "\r\n"):
            with self.subTest(ending=ending), TemporaryDirectory() as directory:
                card = Path(directory) / "all_tasks/TASK-FOO-0001.md"
                card.parent.mkdir()
                card.write_bytes(OLD_TASK.replace("\n", ending).encode())
                for _ in range(2):
                    migration0_1.migrate(Path(directory))
                    self.assertEqual(card.read_bytes().decode(), NEW_TASK.replace("\n", ending))

    def test_version_1_names_a_card_it_cannot_read(self):
        for text, message in (("# Task\n## Fields\nno row\n", "not a field row: no row"),
                              (f"# Task\n## Comments\n### {FIRST}\n{{FIELD_AUTHOR}}:{{ana}}\n", "a comment needs one")):
            with self.subTest(text=text), TemporaryDirectory() as directory:
                card = Path(directory) / "all_tasks/TASK-FOO-0001.md"
                card.parent.mkdir()
                card.write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, f"all_tasks/TASK-FOO-0001.md: {message}"):
                    migration0_1.migrate(Path(directory))


class CodeMigrationTests(unittest.TestCase):
    def setUp(self):
        directory = TrackerDirectory("task-tracking")
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name).resolve()
        self.tracker = self.repo / "task-tracking"
        self.version = self.tracker / "CONFIG/code-version"
        self.task = self.tracker / "all_tasks/TASK-FOO-0001.md"
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "fusitask.trackingRoot", "task-tracking")
        cwd = Path.cwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(self.repo)

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True, text=True).stdout

    def commit_version_0(self):
        """Commit a version 0 tracker with one task, one sprint, and one profile."""
        self.version.unlink()
        (self.tracker / "CONFIG/task-fields.md").write_text(
            '## Schema\n\n```json\n{"version": 1, "fields": {"FIELD_NOTE": {"type": "string", "required": false}}}\n```\n',
            encoding="utf-8")
        for path, text in {
            self.task: OLD_TASK,
            self.tracker / "all_sprints/SPRINT-FOO-0001.md": "# Sprint\n\n## Fields\n{FIELD_ID}:{SPRINT-FOO-0001}\n"
            "{FIELD_STATE}:{OPEN}\n{FIELD_START_TIME}:{}\n{FIELD_DURATION}:{}\n{FIELD_END_TIME}:{}\n{FIELD_CLOSED_AT}:{}\n"
            "## Description\n## Tasks\n### TODO\n### IN_PROGRESS\n### DONE\n",
            self.tracker / "all_users/Ana_Silva.md": "# Ana Silva\n\n## Fields\n{FIELD_ID}:{Ana_Silva}\n## Epics\n## Tasks\n",
        }.items():
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "Version 0")

    def data(self):
        return {path: path.read_bytes() for path in self.tracker.rglob("*") if path.is_file()}

    def test_the_hook_migrates_and_stages_a_version_0_tracker_then_applies_ordinary_edits(self):
        self.commit_version_0()
        # The tools can change in the same commit.
        (self.repo / "tool.py").write_text("new\n", encoding="utf-8")
        self.git("add", "tool.py")
        self.assertEqual(pre_commit(), 0)
        self.git("commit", "-qm", "Migrate")
        self.assertEqual(self.git("show", "HEAD:task-tracking/all_tasks/TASK-FOO-0001.md"), NEW_TASK)
        self.assertEqual(self.git("show", "HEAD:task-tracking/CONFIG/code-version"), "1\n")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(validate_cards(self.tracker)[1], [])

        migrated = self.data()
        self.assertIsNone(migrate_code_version(self.tracker))
        self.assertEqual(self.data(), migrated)
        self.task.write_text(NEW_TASK.replace("| FIELD_ASSIGNEE | |", "| FIELD_ASSIGNEE | Ana_Silva |"), encoding="utf-8")
        self.assertEqual(pre_commit(), 0)
        self.assertIn("- [TASK-FOO-0001](", (self.tracker / "all_users/Ana_Silva.md").read_text(encoding="utf-8"))

    def test_writing_a_migrated_card_changes_nothing(self):
        self.commit_version_0()
        migrate_code_version(self.tracker)
        self.git("add", "-A")
        self.git("commit", "-qm", "Migrate")
        sprint = self.tracker / "all_sprints/SPRINT-FOO-0001.md"
        for card in (self.task, sprint):
            card.write_text(card.read_text(encoding="utf-8").replace("## Description\n", "## Description\nEdited\n"),
                            encoding="utf-8")
        edited = self.data()
        list(sync_card_changes(self.tracker))
        self.assertEqual({path: self.data()[path] for path in (self.task, sprint)},
                         {path: edited[path] for path in (self.task, sprint)})

    def test_a_migration_refuses_other_tracker_changes_and_writes_nothing(self):
        self.commit_version_0()
        new = self.tracker / "all_tasks/TASK-FOO-0002.md"
        profile = self.tracker / "all_users/Ana_Silva.md"
        for path, edit in (
            (self.task, lambda: self.task.write_text(OLD_TASK + "More.\n", encoding="utf-8")),
            (new, lambda: new.write_text("# New\n", encoding="utf-8")),
            (profile, profile.unlink),
        ):
            with self.subTest(path=path.name):
                edit()
                before = self.data()
                with self.assertRaisesRegex(ValueError, f"cannot include(.|\\n)*\\n{path.relative_to(self.tracker).as_posix()}$"):
                    migrate_code_version(self.tracker)
                self.assertEqual(self.data(), before)
                self.git("clean", "-fdq")
                self.git("checkout", "--", ".")

    def test_compare_previews_the_migration_that_the_commit_stages(self):
        self.commit_version_0()

        def fusitask(*args):
            return subprocess.run([sys.executable, str(GIT_STORE / "fusitask.py"), *args], cwd=self.repo,
                                  capture_output=True, text=True)

        for command in ([sys.executable, str(GIT_STORE / "create-project.py"), "BAR"],
                        [sys.executable, str(GIT_STORE / "fusitask.py"), "--place-files"]):
            result = subprocess.run(command, cwd=self.repo, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("CONFIG/code-version is 0, but these tools are at version 1", result.stderr)
        # The commit of a publish migrates, so the older version is no reason to refuse it.
        result = fusitask("--publish")
        self.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)
        result = fusitask("--compare")
        self.assertEqual((result.returncode, result.stdout), (0, "Migrated the tracker from version 0 to 1\n"), result.stderr)
        previewed = self.data()
        self.assertEqual(self.task.read_text(encoding="utf-8"), NEW_TASK)
        self.assertEqual(pre_commit(), 0)
        self.assertEqual(self.data(), previewed)

    def test_missing_steps_run_in_order_from_the_committed_version(self):
        def step(number):
            def migrate(root):
                path = root / "CONFIG/steps.txt"
                path.write_text((path.read_text(encoding="utf-8") if path.is_file() else "") + f"{number}\n", encoding="utf-8")
            return migrate

        steps = self.tracker / "CONFIG/steps.txt"
        with patch.object(code_migration, "MIGRATIONS", (step(1), step(2), step(3))), \
                patch.object(code_migration, "CODE_VERSION", 3):
            for committed, expected in ((None, "1\n2\n3\n"), ("2\n", "3\n")):
                with self.subTest(committed=committed):
                    steps.unlink(missing_ok=True)
                    self.version.unlink(missing_ok=True)
                    if committed is not None:
                        self.version.write_text(committed, encoding="utf-8")
                    self.git("add", "-A")
                    self.git("commit", "-qm", "Committed version")
                    self.assertEqual(migrate_code_version(self.tracker), int(committed or 0))
                    self.assertEqual(steps.read_text(encoding="utf-8"), expected)
                    self.assertEqual(self.version.read_text(encoding="utf-8"), "3\n")

    def test_a_newer_or_broken_version_is_refused(self):
        for text, message in (("2\n", "is 2, but these tools are at version 1: update git-store/"),
                              ("one\n", "expected one whole number, not 'one'")):
            with self.subTest(text=text):
                self.version.write_text(text, encoding="utf-8")
                self.git("add", "-A")
                self.git("commit", "-qm", "Version")
                with self.assertRaisesRegex(ValueError, message):
                    migrate_code_version(self.tracker)

    def test_the_starter_is_at_the_code_version_and_its_first_commit_is_not_a_migration(self):
        self.assertEqual((GIT_STORE / "starter/CONFIG/code-version").read_text(encoding="utf-8"), f"{CODE_VERSION}\n")
        self.assertIsNone(migrate_code_version(self.tracker))
        self.version.unlink()
        with self.assertRaisesRegex(ValueError, "CONFIG/code-version is 0"):
            migrate_code_version(self.tracker)


if __name__ == "__main__":
    unittest.main()
