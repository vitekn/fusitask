"""Set up a shipped tracker as its README shows, publish to origin, and set up a clone."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from harness import E2ETestCase, Report, ShippedTracker


class SetupTests(E2ETestCase):
    def test_the_readme_setup_commits_the_starter_and_publish_pushes_from_each_clone(self):
        steps = self.tracker.set_up()
        self.expect_success(*steps)
        first = steps[-3]
        self.expect(first, "A\ttracking/CONFIG/repository.md" in first.changed, "the first commit holds the starter")

        self.tracker.copy_template("Write the first task", "task", "all_tasks/TASK-FOO-0001.md",
                                   TITLE="Validate the address", TASK_ID="TASK-FOO-0001")
        publish = self.tracker.publish("Publish the task")
        self.expect_success(publish)
        self.expect(publish, "fusitask: applied TASK-FOO-0001" in publish.stderr, "the hook applies the new task")
        self.expect_pushed(self.tracker, publish)

        clone, steps = self.tracker.clone("clone", "Ben Lee")
        self.expect_success(*steps)
        clone.copy_template("Write a task draft in the clone", "task", "all_tasks/address.md",
                            TITLE="Check the postcode", TASK_ID="TASK-FOO-0000")
        publish = clone.publish("Publish the draft from the clone")
        self.expect_success(publish)
        self.expect(publish, "fusitask: placed address.md as TASK-FOO-0002.md" in publish.stderr,
                    "the clone's hook places the draft after the pulled task")
        self.expect_pushed(clone, publish)

    def test_a_code_repository_mounts_the_tracker_and_publishes_a_task_change_from_it(self):
        self.expect_success(*self.tracker.set_up())
        self.tracker.copy_template("Write a task", "task", "all_tasks/TASK-FOO-0001.md", TITLE="Validate the address",
                                   TASK_ID="TASK-FOO-0001")
        self.expect_published("Publish the task")

        mounted, steps = self.tracker.mount("shop", "Ben Lee")
        self.expect_success(*steps)
        mounted.edit("Start the task in the submodule", "all_tasks/TASK-FOO-0001.md", "| FIELD_STATUS | TODO |",
                     "| FIELD_STATUS | IN_PROGRESS |")
        publish = mounted.publish("Publish the change from the submodule")
        self.expect_success(publish)
        self.expect(publish, "fusitask: applied TASK-FOO-0001" in publish.stderr, "the submodule's hook applies the task")
        self.expect(publish, publish.changed == "M\ttracking/all_tasks/TASK-FOO-0001.md\n", "only the task changes")
        self.expect_pushed(mounted, publish)

    def test_the_host_git_configuration_does_not_change_the_setup(self):
        with TemporaryDirectory() as home:
            template = Path(home, "template.txt")
            template.write_text("Host commit template\n", encoding="utf-8")
            Path(home, "git").mkdir()
            Path(home, "git", "config").write_text(
                f"[user]\n\tname = Host User\n\temail = host@example.com\n[commit]\n\tgpgsign = true\n"
                f"\ttemplate = {template.as_posix()}\n[init]\n\tdefaultBranch = master\n", encoding="utf-8")
            # Git reads $XDG_CONFIG_HOME/git/config without a global file. HOME stays, since Python finds
            # user-installed packages through it.
            host = {"XDG_CONFIG_HOME": home, "GIT_CONFIG_GLOBAL": str(Path(home, "git", "config"))}
            with patch.dict(os.environ, host):
                tracker = ShippedTracker(self.tracker.base, self.report)
            self.expect_success(*tracker.set_up())
            tracker.copy_template("Write a task", "task", "all_tasks/TASK-FOO-0001.md", TITLE="Task",
                                  TASK_ID="TASK-FOO-0001")
            publish = tracker.publish("Publish the task")
            self.expect_success(publish)
            author = tracker.git("Show the author", "log", "-1", "--format=%an %s")
            self.expect(author, author.stdout.startswith("Ana Silva update from Ana Silva at "),
                        "the repository's own user commits, with the publish message")


class HarnessTests(unittest.TestCase):
    def test_a_failed_expectation_names_the_report_and_the_step(self):
        class Scenario(E2ETestCase):
            def test_scenario(self):
                step = self.tracker.run("Show the status", "git", "status", "--short", folder=self.tracker.base)
                self.expect(step, False, "the status shows a change")

        # The report's file name holds the class's name, and Windows refuses the "<locals>" in it.
        Scenario.__qualname__ = "Scenario"
        with TemporaryDirectory() as reports, patch.dict(os.environ, {"FUSITASK_E2E_REPORTS": reports}):
            result = unittest.TestResult()
            Scenario("test_scenario").run(result)
            (_, message), = result.failures
            report, = Path(reports).iterdir()
            self.assertIn(f"the status shows a change\nstep: Show the status\nreport: {report}", message)
            text = report.read_text(encoding="utf-8")
            self.assertIn("## 1. Show the status\n\n`$ git status --short` in `.`, exit 128\n", text)
            self.assertIn("fatal: not a git repository", text)
            self.assertTrue(text.endswith('\n**Failed at "Show the status":** the status shows a change\n'), text)

    def test_an_edit_that_does_not_match_once_stops_the_scenario(self):
        with TemporaryDirectory() as base:
            tracker = ShippedTracker(Path(base), Report(Path(base, "report.md"), "edit"))
            tracker.set_up()
            with self.assertRaisesRegex(AssertionError, "holds 0 occurrences of 'missing', not one"):
                tracker.edit("Edit the guide", "README.md", "missing", "found")


if __name__ == "__main__":
    unittest.main()
