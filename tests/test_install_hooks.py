import os
from pathlib import Path
from shutil import copytree
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from fusitask import __version__


PRODUCT = Path(__file__).resolve().parents[1] / "product"
SHIP_PRODUCT = PRODUCT / "ship_product.py"
GIT_STORE = PRODUCT / "git-store"
INSTALLER = GIT_STORE / "install-hooks.py"
CREATE_PROJECT = GIT_STORE / "create-project.py"
FUSITASK = GIT_STORE / "fusitask.py"
STARTER = GIT_STORE / "starter"
TASK = "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n| FIELD_STATUS | TODO |\n"
# The "git publish" of the first installer, which a clone keeps when it only pulls.
OLD_PUBLISH = ('!f() { git add -A && git commit -m "update from $(git config user.name) at '
               '$(date -u +%Y-%m-%dT%H:%M:%SZ)" && if git remote get-url origin >/dev/null 2>&1; then git push origin HEAD; fi; }; f')
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Ana Silva", "GIT_AUTHOR_EMAIL": "ana@example.com",
       "GIT_COMMITTER_NAME": "Ana Silva", "GIT_COMMITTER_EMAIL": "ana@example.com",
       # Let "git submodule add" clone from a local path.
       "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "protocol.file.allow", "GIT_CONFIG_VALUE_0": "always"}


def git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=cwd, env=ENV, check=check, capture_output=True, text=True)


def install(cwd, *args):
    return subprocess.run([sys.executable, str(INSTALLER), *args], cwd=cwd, env=ENV, capture_output=True, text=True)


def run(cwd, *args):
    return subprocess.run([sys.executable, *map(str, args)], cwd=cwd, env=ENV, capture_output=True, text=True)


def config(cwd, name):
    return git(cwd, "config", "--local", "--get", name, check=False).stdout.strip()


class InstallHooksTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)

    def repository(self, name, tracker=None):
        """Create a Git repository, with a copy of the starter at the tracker path when one is given."""
        repo = self.base / name
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        if tracker is not None:
            copytree(STARTER, repo / tracker, dirs_exist_ok=True)
        return repo

    def shipped(self, name):
        """Ship the product to a new folder, then set up its repository as the shipped README shows."""
        repo = self.base / name
        result = run(self.base, SHIP_PRODUCT, name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"Continue with {repo.resolve() / 'README.md'}", result.stdout)
        git(repo, "init", "-q", "-b", "main")
        result = run(repo, "git-store/install-hooks.py", "--tracking-root", "tracking", "--publish")
        self.assertEqual(result.returncode, 0, result.stderr)
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "Initialize tracker")
        return repo, result

    def test_a_shipped_tracker_runs_the_hooks_from_its_own_git_store_copy_in_every_clone(self):
        # A space in the path checks the quoting in the hook scripts.
        repo, result = self.shipped("my tracker")
        self.assertIn(f"Installed Fusitask hooks {__version__} for the tracking root", result.stdout)
        self.assertEqual(config(repo, "fusitask.trackingRoot"), "tracking")
        # The commit holds the shipped files without build output or a second starter.
        files = git(repo, "ls-files").stdout.splitlines()
        self.assertTrue({"README.md", ".gitignore", "git-store/install-hooks.py", "tracking/README.md",
                         "tracking/CONFIG/repository.md", "tracking/all_tasks/.gitkeep"} <= set(files))
        self.assertFalse([path for path in files if path.startswith("git-store/starter/") or "egg-info" in path])
        self.assertEqual(git(repo, "status", "--porcelain").stdout, "")

        git(self.base, "clone", "-q", str(repo), "clone")
        clone = self.base / "clone"
        result = run(clone, "git-store/install-hooks.py", "--tracking-root", "tracking")
        self.assertEqual(result.returncode, 0, result.stderr)
        # The clone's hooks run the clone's own copy of the Git store.
        dispatcher = (clone / ".git/hooks/fusitask/dispatch.py").read_text(encoding="utf-8")
        self.assertIn(repr(str((clone / "git-store/fusitask/src").resolve())), dispatcher)
        (clone / "tracking/all_tasks/TASK-FOO-0001.md").write_text(TASK, encoding="utf-8")
        git(clone, "add", "-A")
        commit = git(clone, "commit", "-m", "First task")
        self.assertIn("fusitask: applied TASK-FOO-0001", commit.stderr)
        self.assertIn("| FIELD_ASSIGNEE | |", git(clone, "show", "HEAD:tracking/all_tasks/TASK-FOO-0001.md").stdout)
        self.assertEqual(git(clone, "status", "--porcelain").stdout, "")

    def test_git_publish_commits_every_new_and_changed_file_and_pushes_when_origin_is_set(self):
        # A space in the path checks the quoting in the alias.
        repo, _ = self.shipped("my tracker")
        git(repo, "config", "user.name", "Ana Silva")
        (repo / "tracking/all_tasks/TASK-FOO-0001.md").write_text(TASK, encoding="utf-8")
        (repo / "notes.md").write_text("notes\n", encoding="utf-8")
        with (repo / "README.md").open("a", encoding="utf-8") as readme:
            readme.write("More.\n")
        result = git(repo, "publish", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("fusitask: applied TASK-FOO-0001", result.stderr)
        self.assertRegex(git(repo, "log", "-1", "--format=%s").stdout,
                         r"^update from Ana Silva at \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\n$")
        self.assertEqual(git(repo, "show", "--name-only", "--format=", "HEAD").stdout.split(),
                         ["README.md", "notes.md", "tracking/all_tasks/TASK-FOO-0001.md"])
        self.assertIn("| FIELD_ASSIGNEE | |", git(repo, "show", "HEAD:tracking/all_tasks/TASK-FOO-0001.md").stdout)
        self.assertEqual(git(repo, "status", "--porcelain").stdout, "")

        # The hook still checks the tracker: a card it cannot read stops the commit.
        head = git(repo, "rev-parse", "HEAD").stdout
        (repo / "tracking/all_tasks/TASK-FOO-0002.md").write_text("# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0002 |\n"
                                                                  "| FIELD_STATUS | LATER |\n", encoding="utf-8")
        result = git(repo, "publish", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("TASK-FOO-0002.md", result.stderr)
        self.assertEqual(git(repo, "rev-parse", "HEAD").stdout, head)

        # With origin set, a successful commit is pushed to the branch of the same name.
        (repo / "tracking/all_tasks/TASK-FOO-0002.md").unlink()
        (repo / "notes.md").write_text("more notes\n", encoding="utf-8")
        git(self.base, "init", "-q", "--bare", "origin.git")
        git(repo, "remote", "add", "origin", str(self.base / "origin.git"))
        result = git(repo, "publish", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(git(repo, "rev-parse", "HEAD").stdout, head)
        self.assertEqual(git(self.base / "origin.git", "rev-parse", "main").stdout,
                         git(repo, "rev-parse", "HEAD").stdout)

    def test_git_publish_pushes_earlier_commits_and_accepts_nothing_to_commit_or_push(self):
        repo, _ = self.shipped("tracker")
        head = git(repo, "rev-parse", "HEAD").stdout
        result = git(repo, "publish", check=False)
        self.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)

        git(self.base, "init", "-q", "--bare", "origin.git")
        git(repo, "remote", "add", "origin", str(self.base / "origin.git"))
        for _ in range(2):
            result = git(repo, "publish", check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(git(repo, "rev-parse", "HEAD").stdout, head)
            self.assertEqual(git(self.base / "origin.git", "rev-parse", "main").stdout, head)

    def test_git_publish_works_from_a_subdirectory_and_a_linked_worktree(self):
        repo, _ = self.shipped("tracker")
        git(self.base, "init", "-q", "--bare", "origin.git")
        git(repo, "remote", "add", "origin", str(self.base / "origin.git"))
        git(repo, "worktree", "add", "-q", "-b", "side", str(self.base / "side"))
        for checkout, branch in ((repo, "main"), (self.base / "side", "side")):
            (checkout / "notes.md").write_text(f"{branch}\n", encoding="utf-8")
            result = git(checkout / "tracking/docs", "publish", check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(git(self.base / "origin.git", "show", f"{branch}:notes.md").stdout, f"{branch}\n")

        # An unpublished commit in the worktree follows what another clone pushed.
        git(self.base, "clone", "-q", "-b", "side", "origin.git", "other")
        (self.base / "other/other.md").write_text("other\n", encoding="utf-8")
        git(self.base / "other", "add", "-A")
        git(self.base / "other", "commit", "-qm", "Other")
        git(self.base / "other", "push", "-q")
        (self.base / "side/tracking/all_tasks/TASK-FOO-0001.md").write_text(TASK, encoding="utf-8")
        git(self.base / "side", "add", "-A")
        git(self.base / "side", "commit", "-qm", "Ours")
        result = git(self.base / "side", "publish", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("fusitask: applied TASK-FOO-0001", result.stderr)
        self.assertEqual(git(self.base / "origin.git", "log", "-2", "--format=%s", "side").stdout, "Ours\nOther\n")

    def test_a_commit_updates_the_git_publish_of_an_older_installer(self):
        repo, _ = self.shipped("tracker")
        installed = config(repo, "alias.publish")
        git(self.base, "init", "-q", "--bare", "-b", "main", "origin.git")
        git(repo, "remote", "add", "origin", str(self.base / "origin.git"))
        git(repo, "publish")
        git(self.base, "clone", "-q", "origin.git", "other")
        (self.base / "other/theirs.md").write_text("theirs\n", encoding="utf-8")
        git(self.base / "other", "add", "-A")
        git(self.base / "other", "commit", "-qm", "Theirs")
        git(self.base / "other", "push", "-q")

        git(repo, "config", "alias.publish", OLD_PUBLISH)
        (repo / "ours.md").write_text("ours\n", encoding="utf-8")
        result = git(repo, "publish", check=False)
        # The old command goes on after the hook has replaced it.
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("fusitask: updated git publish\n", result.stderr)
        self.assertEqual(config(repo, "alias.publish"), installed)
        result = git(repo, "publish", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("updated git publish", result.stderr)
        published = git(self.base / "origin.git", "ls-tree", "--name-only", "main", "ours.md", "theirs.md").stdout
        self.assertEqual(published, "ours.md\ntheirs.md\n")

    def test_a_commit_leaves_another_git_publish_and_continues_when_the_config_is_locked(self):
        repo, _ = self.shipped("tracker")

        def commit():
            result = git(repo, "commit", "--allow-empty", "-m", "Empty", check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stderr

        git(repo, "config", "alias.publish", f"{OLD_PUBLISH} && git status")
        self.assertNotIn("git publish", commit())
        self.assertEqual(config(repo, "alias.publish"), f"{OLD_PUBLISH} && git status")
        git(repo, "config", "--unset", "alias.publish")
        self.assertNotIn("git publish", commit())
        self.assertEqual(config(repo, "alias.publish"), "")
        git(repo, "config", "alias.publish", OLD_PUBLISH)
        lock = repo / ".git/config.lock"
        lock.touch()
        self.assertIn("fusitask: git publish may be an old version. Run install-hooks.py --publish", commit())
        lock.unlink()
        self.assertEqual(config(repo, "alias.publish"), OLD_PUBLISH)

    def test_git_publish_refuses_unmerged_files_and_a_stopped_rebase(self):
        repo, _ = self.shipped("tracker")
        notes = repo / "notes.md"
        for branch, start in (("main", "main"), ("side", "main~1")):
            if branch == "main":
                (repo / "base.md").write_text("base\n", encoding="utf-8")
                git(repo, "add", "-A")
                git(repo, "commit", "-qm", "Base")
            else:
                git(repo, "switch", "-q", "-c", branch, start)
            notes.write_text(f"{branch}\n", encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", branch)
        git(self.base, "init", "-q", "--bare", "origin.git")
        git(repo, "remote", "add", "origin", str(self.base / "origin.git"))

        for command, message in ((("merge", "main"), "git add them. Then run git publish again:\nnotes.md\n"),
                                 (("rebase", "main"), "run git rebase --continue")):
            with self.subTest(command=command[0]):
                self.assertNotEqual(git(repo, *command, check=False).returncode, 0)
                (repo / "new.md").write_text("new\n", encoding="utf-8")
                before = git(repo, "status", "--porcelain").stdout
                self.assertIn("AA notes.md", before)
                result = git(repo, "publish", check=False)
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stderr)
                self.assertEqual(git(repo, "status", "--porcelain").stdout, before)
                self.assertEqual(git(repo, "ls-remote", "origin").stdout, "")
                (repo / "new.md").unlink()
                git(repo, command[0], "--abort")

        # Once the user has added the resolved file, the publish finishes the merge.
        git(repo, "merge", "main", check=False)
        notes.write_text("both\n", encoding="utf-8")
        git(repo, "add", "notes.md")
        result = git(repo, "publish", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.base / "origin.git", "show", "side:notes.md").stdout, "both\n")

    def test_git_publish_leaves_a_conflicting_stash_the_user_applied(self):
        repo, _ = self.shipped("tracker")
        notes = repo / "notes.md"
        notes.write_text("base\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "Base")
        notes.write_text("stashed\n", encoding="utf-8")
        git(repo, "stash")
        notes.write_text("committed\n", encoding="utf-8")
        git(repo, "commit", "-qam", "Change")
        self.assertNotEqual(git(repo, "stash", "pop", check=False).returncode, 0)
        notes.write_text("both\n", encoding="utf-8")
        result = git(repo, "publish", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("git add them. Then run git publish again:\nnotes.md\n", result.stderr)
        self.assertIn("UU notes.md", git(repo, "status", "--porcelain").stdout)
        self.assertNotEqual(git(repo, "stash", "list").stdout, "")

    def test_git_publish_asks_about_a_file_that_one_side_deleted(self):
        repo, _ = self.shipped("tracker")
        for name in ("kept.md", "deleted.md"):
            (repo / name).write_text("base\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "Base")
        git(self.base, "init", "-q", "--bare", "-b", "main", "origin.git")
        git(repo, "remote", "add", "origin", str(self.base / "origin.git"))
        git(repo, "publish")
        git(self.base, "clone", "-q", "origin.git", "other")
        git(self.base / "other", "rm", "-q", "kept.md", "deleted.md")
        git(self.base / "other", "commit", "-qm", "Delete")
        git(self.base / "other", "push", "-q")
        for name in ("kept.md", "deleted.md"):
            (repo / name).write_text("ours\n", encoding="utf-8")
        git(repo, "commit", "-qam", "Ours")

        for _ in range(2):
            result = git(repo, "publish", check=False)
            self.assertEqual(result.returncode, 1)
            self.assertIn("or git rm to delete it:\ndeleted.md\nkept.md\nfusitask: then run git publish again, "
                          "or git rebase --abort to go back\n", result.stderr)
        git(repo, "add", "kept.md")
        git(repo, "rm", "-q", "deleted.md")
        result = git(repo, "publish", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(self.base / "origin.git", "log", "-2", "--format=%s", "main").stdout, "Ours\nDelete\n")
        self.assertEqual(git(self.base / "origin.git", "show", "main:kept.md").stdout, "ours\n")
        self.assertFalse((repo / "deleted.md").exists())

    def test_shipping_refuses_a_destination_that_is_not_empty(self):
        destination = self.base / "used"
        destination.mkdir()
        (destination / "notes.md").write_text("keep\n", encoding="utf-8")
        result = run(self.base, SHIP_PRODUCT, destination)
        self.assertEqual(result.returncode, 1)
        self.assertIn("The destination is not an empty directory", result.stderr)
        self.assertEqual([path.name for path in destination.iterdir()], ["notes.md"])

    def test_an_embedded_tracker_installs_and_a_host_commit_runs_the_hook(self):
        repo = self.repository("host", "task-tracking")
        (repo / "src").mkdir()
        (repo / "src/app.py").write_text("print('app')\n", encoding="utf-8")
        result = install(repo, "--tracking-root", "task-tracking/")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(config(repo, "fusitask.trackingRoot"), "task-tracking")
        # Without --publish the host keeps its own staging: no "git publish".
        self.assertEqual(config(repo, "alias.publish"), "")
        (repo / "task-tracking/all_tasks/TASK-FOO-0001.md").write_text(TASK, encoding="utf-8")
        git(repo, "add", "src")
        commit = git(repo, "commit", "-m", "Host commit")
        self.assertIn("fusitask: applied TASK-FOO-0001", commit.stderr)
        self.assertIn("task-tracking/all_tasks/TASK-FOO-0001.md", git(repo, "show", "--name-only", "HEAD").stdout)

    def test_a_submodule_tracker_is_refused_from_the_host_and_installs_inside_the_submodule(self):
        tracker, _ = self.shipped("tracker")
        host = self.repository("host")
        git(host, "submodule", "add", "-q", str(tracker), "task-tracking")

        result = install(host, "--tracking-root", "task-tracking/tracking")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"Run install-hooks.py inside {(host / 'task-tracking').resolve()} with --tracking-root tracking",
                      result.stderr)
        self.assertEqual(config(host, "core.hooksPath"), "")

        # Install as the shipped README shows, with the submodule's own copy of the Git store.
        submodule = host / "task-tracking"
        result = run(submodule, "git-store/install-hooks.py", "--tracking-root", "tracking")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(Path(config(submodule, "core.hooksPath")),
                         (host / ".git/modules/task-tracking/hooks/fusitask").resolve())
        git(submodule, "switch", "-q", "main")
        (submodule / "tracking/all_tasks/TASK-FOO-0001.md").write_text(TASK, encoding="utf-8")
        git(submodule, "add", "-A")
        self.assertIn("fusitask: applied TASK-FOO-0001", git(submodule, "commit", "-m", "Task").stderr)

    def test_existing_hooks_run_first_and_a_repeated_install_changes_nothing(self):
        repo = self.repository("tracker", ".")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "Starter")
        existing = repo / ".git/hooks/pre-commit"
        existing.write_text('#!/bin/sh\necho "existing pre-commit" >&2\n[ ! -e stop ]\n', encoding="utf-8", newline="\n")
        existing.chmod(0o755)
        post = repo / ".git/hooks/post-commit"
        # A hook can be in any language.
        post.write_text(f'#!{Path(sys.executable).as_posix()}\nimport sys\nprint("existing post-commit", file=sys.stderr)\n',
                        encoding="utf-8", newline="\n")
        post.chmod(0o755)

        self.assertEqual(install(repo, "--tracking-root", ".").returncode, 0)
        hooks_dir = repo / ".git/hooks/fusitask"
        state = ({path.name: path.read_bytes() for path in hooks_dir.iterdir()},
                 git(repo, "config", "--local", "--list").stdout)
        self.assertEqual(config(repo, "fusitask.previousHooksPath"), str((repo / ".git/hooks").resolve()))
        self.assertEqual(install(repo).returncode, 0)
        self.assertEqual(({path.name: path.read_bytes() for path in hooks_dir.iterdir()},
                          git(repo, "config", "--local", "--list").stdout), state)

        (repo / "all_tasks/TASK-FOO-0001.md").write_text(TASK, encoding="utf-8")
        git(repo, "add", "-A")
        commit = git(repo, "commit", "-m", "Task")
        self.assertLess(commit.stderr.index("existing pre-commit"), commit.stderr.index("fusitask: applied"))
        self.assertIn("existing post-commit", commit.stderr)
        # A failing earlier hook stops the commit before the tracker hook runs.
        (repo / "stop").touch()
        (repo / "all_tasks/TASK-FOO-0002.md").write_text(TASK.replace("0001", "0002"), encoding="utf-8")
        git(repo, "add", "-A")
        result = git(repo, "commit", "-m", "Stopped", check=False)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("fusitask:", result.stderr)

    def test_hooks_enabled_by_hand_are_replaced_without_running_twice(self):
        repo = self.repository("tracker", ".")
        git(repo, "config", "core.hooksPath", str(GIT_STORE / "hooks"))
        self.assertEqual(install(repo, "--tracking-root", ".").returncode, 0)
        self.assertEqual(config(repo, "fusitask.previousHooksPath"), "")

    def test_the_starter_quick_start_commits_with_both_ends_in_agreement(self):
        repo = self.repository("tracker", ".")
        self.assertEqual(install(repo, "--tracking-root", ".").returncode, 0)
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "Initialize tracker")

        # Create the project, then copy the templates and fill their placeholders as the starter README shows.
        result = subprocess.run([sys.executable, str(CREATE_PROJECT), "FOO"], cwd=repo, env=ENV, capture_output=True,
                                text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        cards = {
            "all_epics/EPIC-FOO-0001.md": ("epic", {"TITLE": "Checkout", "EPIC_ID": "EPIC-FOO-0001"}),
            "all_tasks/TASK-FOO-0001.md": ("task", {"TITLE": "Validate the shipping address", "TASK_ID": "TASK-FOO-0001"}),
        }
        for path, (template, values) in cards.items():
            text = (repo / f"templates/{template}.md").read_text(encoding="utf-8")
            for name, value in values.items():
                text = text.replace(f"{{{{{name}}}}}", value)
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text, encoding="utf-8")
        lists = repo / "projects/FOO/sprints"
        # Add each relationship at one end, by ID.
        for path, heading in (("all_epics/EPIC-FOO-0001.md", "## Tasks\n"), ("all_sprints/SPRINT-FOO-0001.md", "### TODO\n")):
            card = repo / path
            card.write_text(card.read_text(encoding="utf-8").replace(heading, heading + "- TASK-FOO-0001\n"), encoding="utf-8")
        git(repo, "add", "projects", "all_epics", "all_tasks", "all_sprints")
        git(repo, "commit", "-m", "First project")

        task = (repo / "all_tasks/TASK-FOO-0001.md").read_text(encoding="utf-8")
        self.assertIn("## Epics\n- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)\n", task)
        self.assertIn("## Epics\n- [EPIC-FOO-0001](../../all_epics/EPIC-FOO-0001.md) Checkout\n## Tasks\n"
                      "- [TASK-FOO-0001](../../all_tasks/TASK-FOO-0001.md)\n",
                      (repo / "projects/FOO/readme.md").read_text(encoding="utf-8"))
        self.assertIn("### Backlog\n- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Backlog [OPEN]\n", task)
        self.assertIn("### TODO\n- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Validate the shipping address Assignee:[]\n",
                      (repo / "all_sprints/SPRINT-FOO-0001.md").read_text(encoding="utf-8"))

        # Start the sprint by moving its row to the active list.
        row = (lists / "backlog.md").read_text(encoding="utf-8").split("\n", 1)[1]
        (lists / "backlog.md").write_text("# Backlog\n", encoding="utf-8")
        (lists / "active.md").write_text("# Active\n" + row, encoding="utf-8")
        git(repo, "commit", "-qam", "Start the sprint")
        sprint = (repo / "all_sprints/SPRINT-FOO-0001.md").read_text(encoding="utf-8")
        self.assertIn("| FIELD_STATE | RUNNING |", sprint)
        self.assertIn("| FIELD_DURATION | P14D |", sprint)
        self.assertIn("### Active\n- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Backlog [RUNNING]\n"
                      "### Completed\n### Backlog\n", (repo / "all_tasks/TASK-FOO-0001.md").read_text(encoding="utf-8"))
        self.assertEqual(git(repo, "status", "--porcelain").stdout, "")

    def test_create_project_finds_the_tracker_and_refuses_an_existing_project(self):
        repo = self.repository("host", "task-tracking")

        def create(*args):
            return subprocess.run([sys.executable, str(CREATE_PROJECT), *args], cwd=repo / "task-tracking", env=ENV,
                                  capture_output=True, text=True)

        result = create("FOO")
        self.assertEqual(result.returncode, 1)
        self.assertIn("install-hooks.py --tracking-root", result.stderr)
        result = create("FOO", "--tracking-root", "task-tracking")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((repo / "task-tracking/projects/FOO/sprints/backlog.md").is_file())
        # With the hooks installed, the configured tracker is used.
        self.assertEqual(install(repo, "--tracking-root", "task-tracking").returncode, 0)
        result = create("BAR")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((repo / "task-tracking/projects/BAR/readme.md").is_file())
        result = create("FOO")
        self.assertEqual(result.returncode, 1)
        self.assertIn("The project already exists", result.stderr)

    def test_the_tracker_commands_refuse_a_tracking_root_the_installer_refuses(self):
        outside = self.repository("outside", ".")
        git(outside, "add", "-A")
        git(outside, "commit", "-qm", "Initial")
        host = self.repository("host", "tracking")
        git(host, "submodule", "add", "-q", str(outside), "module")
        (outside / "all_tasks/draft.md").write_text(TASK, encoding="utf-8")
        (host / "module/all_tasks/draft.md").write_text(TASK, encoding="utf-8")

        def files():
            return {path: path.read_bytes() for path in self.base.rglob("*") if path.is_file() and ".git" not in path.parts}

        before = files()
        for option, message in (("../outside", f"The tracking root ../outside is outside the worktree {host.resolve()}"),
                                ("module", f"belongs to the repository at {(host / 'module').resolve()}, such as a submodule"),
                                (".git", "git rev-parse --show-toplevel failed in")):
            for command in ((INSTALLER,), (CREATE_PROJECT, "FOO"), (FUSITASK, "--create-project", "FOO"),
                            (FUSITASK, "--place-files"), (FUSITASK, "--compare")):
                with self.subTest(option=option, command=command):
                    result = run(host, *command, "--tracking-root", option)
                    self.assertEqual(result.returncode, 1)
                    self.assertTrue(message in result.stderr and "Traceback" not in result.stderr, result.stderr)
                    self.assertEqual(files(), before)
        # The same commands accept the tracker the host owns.
        result = run(host, CREATE_PROJECT, "FOO", "--tracking-root", "tracking")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_refusals_change_nothing(self):
        repo = self.repository("tracker", ".")
        (repo / "plain").mkdir()
        outside = self.base / "outside"
        outside.mkdir()
        for args, error in (
            (("--tracking-root", "plain"), "needs a valid CONFIG directory"),
            (("--tracking-root", "../outside"), "is outside the worktree"),
            (("--tracking-root", "missing"), "is not a directory"),
        ):
            with self.subTest(args=args):
                result = install(repo, *args)
                self.assertEqual(result.returncode, 1)
                self.assertIn(error, result.stderr)
                self.assertEqual(git(repo, "config", "--local", "--get-regexp", "fusitask|hookspath", check=False).stdout, "")

        # The hooks were installed over another hooks directory, which was then replaced by a third.
        first, second = self.base / "first-hooks", self.base / "second-hooks"
        git(repo, "config", "core.hooksPath", str(first))
        self.assertEqual(install(repo, "--tracking-root", ".").returncode, 0)
        git(repo, "config", "core.hooksPath", str(second))
        before = git(repo, "config", "--local", "--list").stdout
        result = install(repo)
        self.assertEqual(result.returncode, 1)
        self.assertIn("fusitask.previousHooksPath still runs", result.stderr)
        self.assertEqual(git(repo, "config", "--local", "--list").stdout, before)


if __name__ == "__main__":
    unittest.main()
