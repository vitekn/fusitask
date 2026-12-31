"""List and install the releases of the template repository, for `fusitask.py --upgrade`."""

from pathlib import Path
import re
import subprocess
import sys

from . import __version__
from .git import GitError, run_git


_NO_TEMPLATE = ("fusitask: this repository has no remote named template, which holds the releases. Add it, then run this "
                "again:\ngit remote add template https://github.com/vitekn/fusitask-tracker.git")
_NO_PUBLISH = ("fusitask: git publish is not set up here. In a repository that holds only the tracker, run python3 "
               "git-store/install-hooks.py --publish first. Upgrade a tracker inside a code repository by hand, because "
               "this command would replace the README.md of that project")
# CONFIG/ is left out: it holds the user's settings.
_GUIDES = ("README.md", "tracking/README.md", "tracking/docs", "tracking/templates")


def _version(tag: str) -> tuple[int, ...]:
    """Return the three numbers of the release `tag`, such as `v0.1.0`, or an empty tuple for another tag."""
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", tag)
    return tuple(map(int, match.groups())) if match else ()


def _new_releases(git_root: Path) -> dict[str, str]:
    """Fetch the tags of the remote `template`. Return the subject of each release above `__version__`, oldest first.

    Raises:
        GitError - git fails, such as without a connection
    """
    run_git(git_root, "fetch", "--tags", "template")
    tags = run_git(git_root, "for-each-ref", "--sort=version:refname",
                   "--format=%(refname:strip=2) %(contents:subject)", "refs/tags/v*")
    releases = dict(line.split(" ", 1) for line in tags.splitlines())
    return {tag: subject for tag, subject in releases.items() if _version(tag) > _version(f"v{__version__}")}


def upgrade(git_root: Path, tag: str) -> int:
    """Install the release `tag` in the tracker repository at `git_root`, or print the new releases when it is empty.

    Replace `git-store/`, the shipped guides, and the templates, migrate the cards when the file format changed, and
    stage the result without committing it. Print how to check, publish, or undo it. Return 0.
    Refuse a repository without the remote `template`, a `tag` that is not a new release, uncommitted changes, and a
    clone without `git publish`: change no file, print what to do, and return 1. When the installation fails, print the
    error and how to undo it, and return 1.

    Raises:
        GitError - the fetch or another Git query fails, before any file changes
    """
    if "template" not in run_git(git_root, "remote").splitlines():
        print(_NO_TEMPLATE, file=sys.stderr)
        return 1
    releases = _new_releases(git_root)
    listing = ("\n".join(f"{name}: {subject}" for name, subject in releases.items())
               or f"Fusitask {__version__} is the latest release")
    if not tag:
        print(listing)
        return 0
    if tag not in releases:
        print(f"fusitask: {tag} is not one of the new releases", listing, sep="\n", file=sys.stderr)
        return 1
    if not run_git(git_root, "config", "--local", "--default", "", "--get", "alias.publish").strip():
        print(_NO_PUBLISH, file=sys.stderr)
        return 1
    # The option overrides a user setting that hides new files, which "git add -A" below would stage.
    if run_git(git_root, "status", "--porcelain", "--untracked-files=normal"):
        print("fusitask: save your changes with git publish before the upgrade", file=sys.stderr)
        return 1
    try:
        run_git(git_root, "checkout", "--no-overlay", tag, "--", "git-store")
        run_git(git_root, "checkout", tag, "--", *_GUIDES)
        # Only the new code has the migration steps, and this process runs the old code. It prints its own error.
        subprocess.run([sys.executable, "git-store/fusitask.py", "--compare"], cwd=git_root, check=True)
        run_git(git_root, "add", "-A")
    except (GitError, subprocess.CalledProcessError) as error:
        print(f"fusitask: the upgrade to {tag} failed: {error}\nTo undo it, run git reset --hard", file=sys.stderr)
        return 1
    print(f"Installed {tag} without committing it. Check it with git diff --cached, then run git publish.\n"
          "To undo it instead, run git reset --hard")
    return 0
