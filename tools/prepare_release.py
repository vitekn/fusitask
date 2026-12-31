#!/usr/bin/env python3
"""Write the version of the next release in this checkout, and date its changes in CHANGELOG.md.

Usage: python3 tools/prepare_release.py <version>, such as 0.2.0. It commits nothing.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
INIT = "product/git-store/fusitask/src/fusitask/__init__.py"


def prepare(version: str) -> None:
    """Replace the current version with `version` in the package and the README, and put a heading with `version` and
    today's date below `## Unreleased` in the changelog.

    Raises:
        ValueError - `version` is not three numbers above the current version, or a file does not hold the text to
            replace exactly once; nothing is written
        OSError - a file cannot be read or written
    """
    texts = {name: (ROOT / name).read_text(encoding="utf-8") for name in (INIT, "README.md", "CHANGELOG.md")}
    current = re.findall(r'__version__ = "(.+)"', texts[INIT])[0]
    if (not re.fullmatch(r"\d+\.\d+\.\d+", version)
            or [*map(int, version.split("."))] <= [*map(int, current.split("."))]):
        raise ValueError(f"{version} is not a version above {current}, such as 0.2.0")
    for name, old, new in (
        (INIT, f'"{current}"', f'"{version}"'),
        ("README.md", f"Fusitask is at version {current},", f"Fusitask is at version {version},"),
        ("README.md", f"git clone --branch v{current} ", f"git clone --branch v{version} "),
        ("CHANGELOG.md", "\n## Unreleased\n", f"\n## Unreleased\n\n## {version} ({date.today()})\n"),
    ):
        if texts[name].count(old) != 1:
            raise ValueError(f"{name}: expected {old.strip()!r} once, found it {texts[name].count(old)} times")
        texts[name] = texts[name].replace(old, new)
    for name, text in texts.items():
        (ROOT / name).write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    """Prepare the release of the command-line version and print what is left to do. Return 1 on an error."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version", help="The new version, such as 0.2.0")
    version = parser.parse_args().version
    try:
        prepare(version)
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Prepared {version}. Say in CHANGELOG.md whether it migrates the file format, then check it with git diff")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
