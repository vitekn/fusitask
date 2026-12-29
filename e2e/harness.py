"""Ship Fusitask into temporary repositories, run each scenario step, and report it."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
from tempfile import TemporaryDirectory
import unittest


REPOSITORY = Path(__file__).resolve().parents[1]
SHIP = REPOSITORY / "product" / "ship_product.py"
# Longer than any backtick or tilde run expected in command output.
_FENCE = "~~~~~~"


@dataclass
class Step:
    """One step of a scenario: what it was for, the command and folder, its exit status and output, and the files the
    commit it made changed, empty when `HEAD` did not move."""

    purpose: str
    command: str
    folder: str
    returncode: int
    stdout: str
    stderr: str
    changed: str


class Report:
    """The steps of one test, appended as Markdown to the file at `path`, which starts with `title`."""

    def __init__(self, path: Path, title: str) -> None:
        """Start the report at `path` with the heading `title`, replacing an earlier one."""
        self.path = path
        self.count = 0
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {title}\n", encoding="utf-8")

    def add(self, step: Step) -> None:
        """Append `step` with its command, exit status, output, and changed files."""
        self.count += 1
        parts = [f"\n## {self.count}. {step.purpose}\n\n`$ {step.command}` in `{step.folder}`, exit {step.returncode}\n"]
        for name, text in (("stdout", step.stdout), ("stderr", step.stderr), ("changed by the commit", step.changed)):
            if text:
                parts.append(f"\n{name}:\n\n{_FENCE}text\n{text.rstrip()}\n{_FENCE}\n")
        with self.path.open("a", encoding="utf-8") as report:
            report.write("".join(parts))

    def fail(self, step: Step, expectation: str) -> None:
        """Append that `step` did not meet `expectation`."""
        with self.path.open("a", encoding="utf-8") as report:
            report.write(f"\n**Failed at \"{step.purpose}\":** {expectation}\n")


class ShippedTracker:
    """A repository set up from a shipped Fusitask, as the shipped `README.md` shows, pushing to `origin`.

    Git runs without the host's configuration or prompts, in the C locale.
    """

    def __init__(self, base: Path, report: Report, name: str = "tracker", user: str = "Ana Silva") -> None:
        """Keep the repository folder `name` under `base`, the bare `origin.git` beside it, `report`, and `user`.

        `user` is the Git user name; its email and `fusitask.account` derive from it.
        """
        # The product's messages name resolved paths, and a temporary folder can have another name, as on macOS.
        self.base = base.resolve()
        self.repo = self.base / name
        self.origin = self.base / "origin.git"
        self.report = report
        self.user = user
        (self.base / "gitconfig").touch()
        self.env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        self.env.update(LC_ALL="C", GIT_TERMINAL_PROMPT="0", GIT_CONFIG_GLOBAL=str(self.base / "gitconfig"),
                        GIT_CONFIG_NOSYSTEM="1")

    def set_up(self) -> list[Step]:
        """Ship the product, create the repository and `origin`, install the hooks with `--publish`, and push the first
        commit. Return the steps.
        """
        steps = [self.run("Ship the product", "python3", str(SHIP), self.repo.name, folder=self.base),
                 self.run("Create the shared repository", "git", "init", "-q", "--bare", "origin.git", folder=self.base),
                 self.git("Create the repository", "init", "-b", "master")]
        self._configure()
        steps += [self.run("Install the hooks", "python3", "git-store/install-hooks.py", "--tracking-root", "tracking",
                           "--publish"),
                  self.git("Stage the tracker", "add", "-A"),
                  self.git("Commit the first version", "commit", "-q", "-m", "Initialize tracker"),
                  self.git("Add origin", "remote", "add", "origin", str(self.origin)),
                  self.git("Push the first version", "push", "-q", "-u", "origin", "master")]
        return steps

    def seed(self) -> list[Step]:
        """Create and publish, one card at a time, projects `FOO` and `BAR`; profiles `Ana_Silva` and `Ben_Lee`; epics
        `EPIC-FOO-0001` Checkout and `EPIC-FOO-0002` Payments, assigned to `Ben_Lee`; tasks `TASK-FOO-0001` Validate the
        shipping address, `TASK-FOO-0002` Check the postcode, from a draft, and `TASK-FOO-0003` Charge the card, at
        `IN_PROGRESS`; and the backlog sprint `SPRINT-FOO-0002` Checkout pilot, starting 2027-01-04 for `P14D`. Return
        the steps.
        """
        steps: list[Step] = []
        for code in ("FOO", "BAR"):
            steps += [self.run(f"Create project {code}", "python3", "git-store/create-project.py", code),
                      self.publish(f"Publish project {code}")]
        cards = (("user", "all_users/Ana_Silva.md", {"FULL_NAME": "Ana Silva", "USER_ID": "Ana_Silva"}, None),
                 ("user", "all_users/Ben_Lee.md", {"FULL_NAME": "Ben Lee", "USER_ID": "Ben_Lee"}, None),
                 ("epic", "all_epics/EPIC-FOO-0001.md", {"TITLE": "Checkout", "EPIC_ID": "EPIC-FOO-0001"}, None),
                 ("epic", "all_epics/EPIC-FOO-0002.md", {"TITLE": "Payments", "EPIC_ID": "EPIC-FOO-0002"},
                  ("| FIELD_ASSIGNEE | |", "| FIELD_ASSIGNEE | Ben_Lee |")),
                 ("task", "all_tasks/TASK-FOO-0001.md",
                  {"TITLE": "Validate the shipping address", "TASK_ID": "TASK-FOO-0001"}, None),
                 ("task", "all_tasks/postcode.md", {"TITLE": "Check the postcode", "TASK_ID": "TASK-FOO-0000"}, None),
                 ("task", "all_tasks/TASK-FOO-0003.md", {"TITLE": "Charge the card", "TASK_ID": "TASK-FOO-0003"},
                  ("| FIELD_STATUS | TODO |", "| FIELD_STATUS | IN_PROGRESS |")),
                 ("sprint", "all_sprints/SPRINT-FOO-0002.md", {"TITLE": "Checkout pilot", "SPRINT_ID": "SPRINT-FOO-0002"},
                  ("| FIELD_START_TIME | |\n| FIELD_DURATION | |",
                   "| FIELD_START_TIME | 2027-01-04T09:00:00Z |\n| FIELD_DURATION | P14D |")))
        for template, path, placeholders, change in cards:
            self.copy_template(f"Write {path}", template, path, **placeholders)
            if change:
                self.edit(f"Fill in {path}", path, *change)
            steps.append(self.publish(f"Publish {path}"))
        return steps

    def clone(self, name: str, user: str) -> tuple[ShippedTracker, list[Step]]:
        """Clone `origin` into the folder `name` for `user` and install its hooks as the README says. Return the clone
        and the steps."""
        other = ShippedTracker(self.base, self.report, name, user)
        steps = [other.run("Clone the repository", "git", "clone", "-q", str(self.origin), name, folder=self.base)]
        other._configure()
        steps.append(other.run("Install the hooks in the clone", "python3", "git-store/install-hooks.py",
                               "--tracking-root", "tracking", "--publish"))
        return other, steps

    def mount(self, host: str, user: str) -> tuple[ShippedTracker, list[Step]]:
        """Create the repository folder `host`, mount `origin` in it as the submodule `task-tracking` for `user`, and
        install its hooks as the README says. Return the submodule and the steps."""
        other = ShippedTracker(self.base, self.report, f"{host}/task-tracking", user)
        # Git takes a submodule from a local path only with this setting. A server's URL does not need it.
        (self.base / "gitconfig").write_text(f"[user]\n\tname = {user}\n\temail = host@example.com\n"
                                             "[protocol \"file\"]\n\tallow = always\n", encoding="utf-8")
        folder = self.base / host
        steps = [other.run("Create the code repository", "git", "init", "-q", host, folder=self.base),
                 other.run("Mount the tracker", "git", "submodule", "add", str(self.origin), "task-tracking",
                           folder=folder),
                 other.run("Commit the submodule", "git", "commit", "-m", "Add task tracker", folder=folder)]
        other._configure()
        steps.append(other.run("Install the hooks in the submodule", "python3", "git-store/install-hooks.py",
                               "--tracking-root", "tracking", "--publish"))
        return other, steps

    def _configure(self) -> None:
        """Set the repository's user name and email and `fusitask.account` from `user`."""
        account = self.user.replace(" ", "_")
        for name, value in (("user.name", self.user), ("user.email", f"{account.lower()}@example.com"),
                            ("fusitask.account", account)):
            subprocess.run(["git", "config", name, value], cwd=self.repo, env=self.env, check=True)

    def run(self, purpose: str, *command: str, folder: Path | None = None) -> Step:
        """Run `command` in `folder`, the repository by default, for `purpose`; record and return the step.

        A command `python3` runs this interpreter.
        """
        cwd = folder or self.repo
        # A clone or a new repository has no commit of its own to report.
        existed = (self.repo / ".git").exists()
        before = self._head()
        program = sys.executable if command[0] == "python3" else command[0]
        result = subprocess.run([program, *command[1:]], cwd=cwd, env=self.env, capture_output=True, text=True)
        after = self._head()
        changed = ""
        if existed and after is not None and after != before:
            changed = self._git_output("show", "--name-status", "--format=", after)
        step = Step(purpose, shlex.join(command), cwd.relative_to(self.base).as_posix() or ".", result.returncode,
                    result.stdout, result.stderr, changed)
        self.report.add(step)
        return step

    def git(self, purpose: str, *args: str) -> Step:
        """Run `git` with `args` in the repository for `purpose`; record and return the step."""
        return self.run(purpose, "git", *args)

    def publish(self, purpose: str) -> Step:
        """Run `git publish` for `purpose`; record and return the step."""
        return self.git(purpose, "publish")

    def check(self, purpose: str) -> Step:
        """Run `python3 git-store/fusitask.py --check` for `purpose`; record and return the step."""
        return self.run(purpose, "python3", "git-store/fusitask.py", "--check")

    def copy_template(self, purpose: str, template: str, path: str, **placeholders: str) -> Path:
        """Copy `templates/<template>.md` of the tracker to the tracker-relative `path`, replacing each `{{NAME}}` in
        `placeholders` with its value, for `purpose`. Record the step and return the new file."""
        tracking = self.repo / "tracking"
        text = (tracking / "templates" / f"{template}.md").read_text(encoding="utf-8")
        for name, value in placeholders.items():
            text = text.replace(f"{{{{{name}}}}}", value)
        target = tracking / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        filled = ", ".join(f"{name}={value}" for name, value in placeholders.items())
        self._record_edit(purpose, f"copy templates/{template}.md to {path}" + (f" with {filled}" if filled else ""))
        return target

    def edit(self, purpose: str, path: str, old: str, new: str) -> None:
        """Replace the one occurrence of `old` with `new` in the tracker-relative `path`, for `purpose`; record it.

        Raises:
            AssertionError - `old` does not occur exactly once
        """
        target = self.repo / "tracking" / path
        text = target.read_text(encoding="utf-8")
        if text.count(old) != 1:
            raise AssertionError(f"{path} holds {text.count(old)} occurrences of {old!r}, not one")
        target.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
        self._record_edit(purpose, f"in {path}, replace {old!r} with {new!r}")

    def _record_edit(self, purpose: str, description: str) -> None:
        """Record a file edit described by `description` as a step that ran no command."""
        self.report.add(Step(purpose, description, self.repo.name, 0, "", "", ""))

    def _head(self) -> str | None:
        """Return the commit `HEAD` names, or None without a repository or a first commit."""
        if not (self.repo / ".git").exists():
            return None
        result = subprocess.run(["git", "rev-parse", "-q", "--verify", "HEAD"], cwd=self.repo, env=self.env,
                                capture_output=True, text=True)
        return result.stdout.strip() if result.returncode == 0 else None

    def _git_output(self, *args: str) -> str:
        """Return the output of `git` with `args` in the repository.

        Raises:
            subprocess.CalledProcessError - git fails
        """
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True, capture_output=True,
                              text=True).stdout


class E2ETestCase(unittest.TestCase):
    """A test with a `ShippedTracker` in a temporary folder and a report in `FUSITASK_E2E_REPORTS`, or a temporary
    folder, named after the test."""

    def setUp(self) -> None:
        """Create the temporary folder, the report, and the tracker, which is not set up yet."""
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        reports = Path(os.environ.get("FUSITASK_E2E_REPORTS") or Path(tempfile.gettempdir()) / "fusitask-e2e-reports")
        self.report = Report(reports / f"{self.id()}.md", self.id())
        self.tracker = ShippedTracker(Path(directory.name), self.report)

    def expect(self, step: Step, met: bool, expectation: str) -> None:
        """Fail unless `met`, marking `step` in the report and naming the report, the step, and `expectation`."""
        if not met:
            self.report.fail(step, expectation)
            self.fail(f"{expectation}\nstep: {step.purpose}\nreport: {self.report.path}")

    def expect_success(self, *steps: Step) -> None:
        """Expect each of `steps` to exit with status 0."""
        for step in steps:
            self.expect(step, step.returncode == 0, f"`{step.command}` exits with status 0")

    def expect_pushed(self, tracker: ShippedTracker, step: Step) -> None:
        """Expect `origin`'s master to be the `HEAD` of `tracker` after `step`."""
        head = tracker.git("Show the commit", "rev-parse", "HEAD")
        remote = tracker.git("Show origin's master", "ls-remote", "origin", "refs/heads/master")
        self.expect(step, remote.stdout.split()[:1] == head.stdout.split(), "the publish pushes to origin's master")

    def expect_published(self, purpose: str) -> Step:
        """Run `git publish` for `purpose`, expect it to succeed and push, and return its step."""
        publish = self.tracker.publish(purpose)
        self.expect_success(publish)
        self.expect_pushed(self.tracker, publish)
        return publish

    def expect_refused(self, purpose: str, path: str, line: int, fix: str) -> Step:
        """Run `git publish` for `purpose`, expect it to fail with a message naming the tracker-relative `path`, its
        first `line`, and `fix`, and to leave `origin`'s master where it was. Return the step."""
        before = self.tracker.git("Show origin's master", "ls-remote", "origin", "refs/heads/master").stdout
        publish = self.tracker.publish(purpose)
        self.expect(publish, publish.returncode != 0, "the publish fails")
        self.expect(publish, f"file: {self.tracker.repo / 'tracking' / path}\nline(s): {line} - " in publish.stderr,
                    f"the message names {path} and line {line}")
        self.expect(publish, fix in publish.stderr, f"the message says {fix!r}")
        after = self.tracker.git("Show origin's master", "ls-remote", "origin", "refs/heads/master").stdout
        self.expect(publish, after == before, "the publish pushes nothing")
        return publish

    def expect_card(self, step: Step, path: str, text: str) -> None:
        """Expect the tracker-relative card `path` to hold `text` after `step`."""
        card = (self.tracker.repo / "tracking" / path).read_text(encoding="utf-8")
        self.expect(step, text in card, f"{path} holds {text!r}")
