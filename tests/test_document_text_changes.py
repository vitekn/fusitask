import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from git_directory import GitDirectory
from fusitask.git import GitError, changed_files, historical_tracking_root
from fusitask.model.base_types import DocumentText


class DocumentTextChangesTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.git("init", "-q")
        self.path = self.root / "task [draft].md"
        self.path.write_text("one\ntwo\nthree\nfour\nfive\n", encoding="utf-8")
        self.git("add", "--", self.path.name)
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "Initial file")

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True,
        )

    def test_from_text_marks_every_line_changed(self):
        self.assertEqual(DocumentText.from_text("first\r\n\nlast").changed_lines, {1, 2, 3})
        self.assertEqual(DocumentText.from_text("").changed_lines, set())

    def test_staged_and_unstaged_changes_use_current_line_numbers(self):
        self.assertEqual(DocumentText.from_file(self.path).changed_lines, set())
        self.path.write_text("one\nTWO\nthree\nfour\nfive\n", encoding="utf-8")
        self.git("add", "--", self.path.name)
        self.path.write_text("one\nTWO\nthree\nfour\nFIVE\nnew\n", encoding="utf-8")
        document = DocumentText.from_file(self.path)
        self.assertEqual(document.changed_lines, {2, 5, 6})
        sliced = document.slice(3, -1)
        self.assertEqual(sliced.changed_lines, {5, 6})
        self.assertEqual([number for number, _ in sliced], [4, 5, 6])

    def test_deleted_lines_have_no_current_line_number(self):
        self.path.write_text("one\nthree\nfour\nfive\n", encoding="utf-8")
        self.assertEqual(DocumentText.from_file(self.path).changed_lines, set())

    def test_new_files_mark_every_line_changed(self):
        path = self.root / "new.md"
        path.write_text("first\nsecond\n", encoding="utf-8")
        self.assertEqual(DocumentText.from_file(path).changed_lines, {1, 2})
        self.git("add", "new.md")
        self.assertEqual(DocumentText.from_file(path).changed_lines, {1, 2})

    def test_a_checkout_keeps_its_own_index_during_a_commit(self):
        self.git("rm", "-q", "--cached", "--", ":(literal)" + self.path.name)
        index = self.root.resolve() / ".git" / "index"
        staged = index.read_bytes()
        with patch.dict(os.environ, GIT_INDEX_FILE=str(index)), historical_tracking_root(self.root, "HEAD") as checkout:
            self.assertEqual(changed_files(checkout), {})
        self.assertEqual(index.read_bytes(), staged)

    def test_one_listing_gives_every_changed_file_its_lines(self):
        names = ("staged.md", "Éva_李.md", "my file.md", "headers.md")
        if os.name != "nt":  # Windows refuses a quote and a tab in a file name.
            names = ('a "quoted"\tname.md', *names)
        for name in names:
            (self.root / name).write_text("one\ntwo\nthree", encoding="utf-8")
        (self.root / ".gitignore").write_text("ignored.md\n", encoding="utf-8")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "Files")
        # An added line that looks like the header of another file does not take over the next hunk.
        (self.root / "headers.md").write_text("++ b/staged.md\ntwo\nTHREE", encoding="utf-8")
        for name in names[:-1]:
            (self.root / name).write_text("one\ntwo\nTHREE\nfour\n", encoding="utf-8")
        (self.root / "added.md").write_text("one\ntwo\n", encoding="utf-8")
        self.git("add", "staged.md", "added.md")
        (self.root / "staged.md").write_text("ONE\ntwo\nTHREE\nfour\n", encoding="utf-8")
        for name in ("untracked.md", "ignored.md"):
            (self.root / name).write_text("one\n", encoding="utf-8")
        self.git("config", "diff.mnemonicPrefix", "true")

        expected = {name: {3, 4} for name in names} | {
            "headers.md": {1, 3}, "staged.md": {1, 3, 4}, "added.md": {1, 2}, "untracked.md": None, "ignored.md": None,
        }
        self.assertEqual(changed_files(self.root), {self.root / name: lines for name, lines in expected.items()})
        for path in self.root.glob("*.md"):
            with self.subTest(path=path.name):
                lines = expected.get(path.name, set())
                self.assertEqual(DocumentText.from_file(path).changed_lines, {1} if lines is None else lines)

    def test_files_in_a_repository_without_commits_mark_every_line_changed(self):
        with GitDirectory() as directory:
            path = Path(directory) / "first.md"
            path.write_bytes(b"one\r\ntwo\n")
            subprocess.run(["git", "add", "first.md"], cwd=directory, check=True)
            document = DocumentText.from_file(path)
            self.assertEqual(document.changed_lines, {1, 2})
            self.assertEqual(document.get_text(), "one\r\ntwo\n")

    def test_files_outside_git_are_refused(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "outside.md"
            path.write_text("one\n", encoding="utf-8")
            with self.assertRaises(GitError):
                DocumentText.from_file(path)

    def test_append_uses_source_line_numbers_and_marks_each_new_line(self):
        document = DocumentText("tracker", "task.md", [(5, "five\n"), (9, "nine\n")], {9})
        document.append("ten\neleven")
        self.assertEqual(document.get_lines(2, -1), [(10, "ten\n"), (11, "eleven\n")])
        self.assertEqual(document.changed_lines, {9, 10, 11})
        empty = DocumentText.from_text("")
        empty.append("first")
        self.assertEqual(empty.get_lines(0, -1), [(1, "first\n")])
        self.assertEqual(empty.changed_lines, {1})
