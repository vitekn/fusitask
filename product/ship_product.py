#!/usr/bin/env python3
"""Copy the Fusitask tools, the starter tracker, and the repository files into a new tracker repository.

Run it from a release checkout: python3 product/ship_product.py [destination]. The destination defaults to the current
directory and must be empty or missing. Its README.md explains how to continue.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from shutil import copytree, ignore_patterns
import sys

PRODUCT = Path(__file__).resolve().parent
GIT_STORE = PRODUCT / "git-store"
sys.path.insert(0, str(GIT_STORE / "fusitask" / "src"))

from fusitask import __version__  # noqa: E402

BUILD_OUTPUT = ("__pycache__", "*.egg-info", "build", "dist")


def ship(destination: Path) -> None:
    """Copy the repository files, `git-store/`, and the starter as `tracking/` to `destination`.

    `git-store/` leaves out `starter/`, and both leave out build output. Copy symbolic links as files.

    Raises:
        FileExistsError - `destination` is not an empty or missing directory
        OSError - a copy fails
    """
    if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
        raise FileExistsError(f"The destination is not an empty directory: {destination}")
    copytree(PRODUCT / "tracker-repo", destination, dirs_exist_ok=True)
    copytree(GIT_STORE, destination / "git-store", ignore=ignore_patterns("starter", *BUILD_OUTPUT))
    copytree(GIT_STORE / "starter", destination / "tracking", ignore=ignore_patterns(*BUILD_OUTPUT))


def main() -> int:
    """Ship to the command-line destination, `.` by default, and print where to continue. Return 1 on an `OSError`."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("destination", nargs="?", default=".", help="An empty or missing directory. Defaults to .")
    destination = Path(parser.parse_args().destination).resolve()
    try:
        ship(destination)
    except OSError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Shipped Fusitask {__version__} to {destination}. Continue with {destination / 'README.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
