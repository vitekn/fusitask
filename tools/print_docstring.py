#!/usr/bin/env python3
"""Print the docstring of a function, method, or class in a Python file, without importing the file.

Usage: python3 tools/print_docstring.py <file> <name>, where name is `function`, `Class`, or `Class.method`.
"""

from __future__ import annotations

import argparse
import ast
from collections.abc import Iterator
from pathlib import Path
import sys

Definition = ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef


def definitions(node: ast.AST, prefix: str = "") -> Iterator[tuple[str, Definition]]:
    """Yield each function, method, and class under `node`, in source order, with its dotted name: `Class.method`."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, Definition):
            name = f"{prefix}{child.name}"
            yield name, child
            yield from definitions(child, f"{name}.")


def find_docstrings(source: str, name: str) -> list[tuple[str, str | None]]:
    """Return the dotted name and docstring, or None without one, of each definition `name` names in `source`.

    A dotted `name` matches that exact path. A bare `name` matches a top-level definition, or else every nested
    one of that name.

    Raises:
        SyntaxError - `source` is not valid Python
    """
    found = list(definitions(ast.parse(source)))
    exact = [(path, node) for path, node in found if path == name]
    matches = exact or ([] if "." in name else [(path, node) for path, node in found if node.name == name])
    return [(path, ast.get_docstring(node)) for path, node in matches]


def main() -> int:
    """Print the docstrings for the command-line file and name. Return 1 when nothing matches or a match has none."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", type=Path)
    parser.add_argument("name", help="function, Class, or Class.method")
    args = parser.parse_args()
    try:
        matches = find_docstrings(args.file.read_text(encoding="utf-8"), args.name)
    except (OSError, SyntaxError) as error:
        print(f"{args.file}: {error}", file=sys.stderr)
        return 1
    if not matches:
        print(f"{args.file}: no function or class named {args.name}", file=sys.stderr)
        return 1
    for index, (path, docstring) in enumerate(matches):
        if len(matches) > 1:
            print(("\n" if index else "") + f"{path}:")
        print(docstring if docstring is not None else f"{path} has no docstring")
    return 0 if all(docstring is not None for _, docstring in matches) else 1


if __name__ == "__main__":
    raise SystemExit(main())
