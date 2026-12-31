"""Upgrade a tracker to the releases of a template repository, as the shipped README.md shows."""

from pathlib import Path
import re
import unittest

from harness import SHIP, E2ETestCase, Step


INIT = "git-store/fusitask/src/fusitask/__init__.py"
MIGRATIONS = "git-store/fusitask/src/fusitask/code_migration"
MIGRATE = '''def migrate(tracking_root):
    for card in (tracking_root / "all_tasks").glob("*.md"):
        text = card.read_text(encoding="utf-8")
        card.write_text(text.replace("## Description\\n", "## Description\\nMigrated.\\n"), encoding="utf-8")
'''


class UpgradeTests(E2ETestCase):
    def setUp(self):
        """Set up the shipped tracker with a published task and its own template, and a template repository that holds
        the same version, tagged as a release."""
        super().setUp()
        self.expect_success(*self.tracker.set_up())
        self.tracker.copy_template("Write a task", "task", "all_tasks/TASK-FOO-0001.md", TITLE="Validate the address",
                                   TASK_ID="TASK-FOO-0001")
        self.tracker.copy_template("Write our own template", "task", "templates/bug.md", TITLE="Bug")
        self.expect_published("Publish the task and the template")
        self.template = self.tracker.base / "template"
        self.version = re.search(r'__version__ = "(.+)"', (self.tracker.repo / INIT).read_text(encoding="utf-8"))[1]
        self.expect_success(
            self.tracker.run("Ship the template", "python3", str(SHIP), "template", folder=self.tracker.base),
            self.in_template("init", "-q", "-b", "main"),
            self.in_template("config", "user.name", "Release"),
            self.in_template("config", "user.email", "release@example.com"))
        self.release(f"v{self.version}", "The installed version")

    def in_template(self, *args: str) -> Step:
        """Run `git` with `args` in the template repository, record the step, and return it."""
        return self.tracker.run("Prepare the template", "git", *args, folder=self.template)

    def release(self, tag: str, subject: str) -> None:
        """Commit the files of the template repository with the message `subject`, and tag the commit `tag`."""
        self.expect_success(self.in_template("add", "-A"),
                            self.in_template("commit", "-q", "--allow-empty", "-m", f"{subject}\n\nMore about it."),
                            self.in_template("tag", tag))

    def release_changes(self, migrate: str = "") -> None:
        """Release v99.0.0, which changes the version, a guide, a template, and `CONFIG/`, adds a module, and drops a
        file. With `migrate`, the code of a migration step, it also changes the file format."""
        def write(path: str, text: str, mode: str = "a") -> None:
            with (self.template / path).open(mode, encoding="utf-8", newline="\n") as file:
                file.write(text)

        write(INIT, '__version__ = "99.0.0"\n')
        write("git-store/fusitask/src/fusitask/added.py", '"""New in this release."""\n')
        (self.template / "git-store/pyproject.toml").unlink()
        for path in ("README.md", "tracking/docs/workflows.md", "tracking/templates/task.md", "tracking/CONFIG/repository.md"):
            write(path, "\nNew in this release.\n")
        if migrate:
            write(f"{MIGRATIONS}/migration_test.py", migrate)
            write(f"{MIGRATIONS}/__init__.py", "\nfrom . import migration_test\n"
                  "MIGRATIONS = (*MIGRATIONS, migration_test.migrate)\nCODE_VERSION = len(MIGRATIONS)\n")
        self.release("v99.0.0", "Change the guides")

    def upgrade(self, *tag: str) -> Step:
        """Run `fusitask.py --upgrade` with the optional `tag`; record and return the step."""
        return self.tracker.run("Upgrade", "python3", "git-store/fusitask.py", "--upgrade", *tag)

    def add_remote(self) -> None:
        """Name the template repository as the remote `template` of the tracker."""
        self.expect_success(self.tracker.git("Add the template", "remote", "add", "template", str(self.template)))

    def output(self, *args: str) -> str:
        """Return the output of `git` with `args` in the tracker."""
        step = self.tracker.git("Look at the tracker", *args)
        self.expect_success(step)
        return step.stdout

    def expect_refused_upgrade(self, message: str, *tag: str) -> Step:
        """Expect an upgrade with the optional `tag` to fail with `message` on stderr and leave the files, the index,
        and `HEAD` as they were. Return the step."""
        state = ("status", "--porcelain", "--untracked-files=normal"), ("diff", "HEAD"), ("rev-parse", "HEAD")
        before = [self.output(*args) for args in state]
        step = self.upgrade(*tag)
        self.expect(step, step.returncode == 1, "the upgrade exits with status 1")
        self.expect(step, message in step.stderr, f"the message says {message!r}")
        self.expect(step, [self.output(*args) for args in state] == before, "the upgrade changes nothing")
        return step

    def test_the_remote_must_be_named_first(self):
        for tag in ((), ("v99.0.0",)):
            self.expect_refused_upgrade("git remote add template https://github.com/vitekn/fusitask-tracker.git", *tag)

    def test_the_list_has_only_newer_releases_from_the_oldest(self):
        self.release("v0.0.1", "An older version")
        self.add_remote()
        step = self.upgrade()
        self.expect_success(step)
        self.expect(step, step.stdout == f"Fusitask {self.version} is the latest release\n", "there is no new release")

        self.release("v99.10.0", "Add queries. Migrates the cards")
        self.release("v99.9.0", "Fix the order")
        self.release("v99.11.0-rc1", "A candidate")
        self.release("nightly", "Another tag")
        step = self.upgrade()
        self.expect_success(step)
        self.expect(step, step.stdout == "v99.9.0: Fix the order\nv99.10.0: Add queries. Migrates the cards\n",
                    "only the two new releases are listed, in the order of their numbers")

    def test_an_upgrade_that_cannot_start_changes_nothing(self):
        self.release_changes()
        self.add_remote()
        for tag in ("v98.0.0", f"v{self.version}", "main"):
            self.expect_refused_upgrade(f"{tag} is not one of the new releases\nv99.0.0: Change the guides\n", tag)

        self.tracker.edit("Edit a card", "all_tasks/TASK-FOO-0001.md", "| FIELD_STATUS | TODO |",
                          "| FIELD_STATUS | IN_PROGRESS |")
        self.expect_refused_upgrade("save your changes with git publish", "v99.0.0")
        self.output("reset", "--hard")
        self.output("config", "status.showUntrackedFiles", "no")
        self.tracker.copy_template("Write a new card", "task", "all_tasks/new.md", TITLE="New", TASK_ID="TASK-FOO-0000")
        self.expect_refused_upgrade("save your changes with git publish", "v99.0.0")
        (self.tracker.repo / "tracking/all_tasks/new.md").unlink()

        self.output("config", "--unset", "alias.publish")
        self.expect_refused_upgrade("git publish is not set up here", "v99.0.0")

    def test_an_upgrade_replaces_the_tools_and_guides_and_can_be_undone(self):
        self.release_changes()
        self.add_remote()
        head = self.output("rev-parse", "HEAD")
        step = self.upgrade("v99.0.0")
        self.expect_success(step)
        for command in ("git diff --cached", "git publish", "git reset --hard"):
            self.expect(step, command in step.stdout, f"the message names {command}")
        self.expect(step, not self.output("diff", "v99.0.0", "--", "git-store", "README.md", "tracking/docs"),
                    "the tools and guides are those of the release")
        self.expect(step, self.output("diff", "--cached", "--name-status").splitlines() == [
            "M\tREADME.md", f"M\t{INIT}", "A\tgit-store/fusitask/src/fusitask/added.py", "D\tgit-store/pyproject.toml",
            "M\ttracking/docs/workflows.md", "M\ttracking/templates/task.md"],
            "everything is staged, without CONFIG/, our own template, or a card")
        self.expect(step, not self.output("diff") and self.output("rev-parse", "HEAD") == head, "nothing is committed")
        self.expect_refused_upgrade("Fusitask 99.0.0 is the latest release", "v99.0.0")

        self.output("reset", "--hard")
        self.expect(step, not self.output("status", "--porcelain"), "the reset leaves no change")
        step = self.upgrade()
        self.expect(step, step.stdout == "v99.0.0: Change the guides\n", "the old version is back")

    def test_an_upgrade_shows_the_migrated_cards_before_git_publish_shares_them(self):
        self.release_changes(MIGRATE)
        self.add_remote()
        step = self.upgrade("v99.0.0")
        self.expect_success(step)
        self.expect(step, "\n+Migrated.\n" in self.output("diff", "--cached", "--", "tracking/all_tasks/TASK-FOO-0001.md"),
                    "the diff shows the migrated card")
        origin = self.output("ls-remote", "origin", "refs/heads/main").split()[0]
        self.expect(step, origin == self.output("rev-parse", "HEAD").strip(), "nothing is pushed")

        publish = self.expect_published("Publish the upgrade")
        self.expect(publish, "M\ttracking/all_tasks/TASK-FOO-0001.md\n" in publish.changed, "the commit holds the card")
        self.expect_card(publish, "all_tasks/TASK-FOO-0001.md", "## Description\nMigrated.\n##")
        self.expect_success(self.tracker.check("Check every card"))

    def test_a_failed_migration_says_how_to_undo_the_upgrade(self):
        self.release_changes('def migrate(tracking_root):\n    raise ValueError("TASK-FOO-0001 cannot be read")\n')
        self.add_remote()
        step = self.upgrade("v99.0.0")
        self.expect(step, step.returncode == 1, "the upgrade exits with status 1")
        for message in ("TASK-FOO-0001 cannot be read", "the upgrade to v99.0.0 failed", "run git reset --hard"):
            self.expect(step, message in step.stderr, f"the message says {message!r}")
        self.output("reset", "--hard")
        self.expect(step, not self.output("status", "--porcelain"), "the reset leaves no change")
        self.expect_success(self.tracker.check("Check every card with the old version"))


if __name__ == "__main__":
    unittest.main()
