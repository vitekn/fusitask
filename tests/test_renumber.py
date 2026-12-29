from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import unittest

from fusitask.model.entity_ids import EpicId, SprintId, TaskId
from fusitask.renumber import _any_id, _without_rows, must_commit_first


def epic(number, title=""):
    return f"[EPIC-FOO-{number:04d}](../../all_epics/EPIC-FOO-{number:04d}.md){title}"


class RenumberTests(unittest.TestCase):
    def test_only_a_whole_id_matches(self):
        pattern = re.compile(_any_id([TaskId("TASK-FOO-0004")]))
        for text in ("TASK-FOO-0004", "(TASK-FOO-0004.md)", "_TASK-FOO-0004_", "TASK-FOO-0004's", "TASK-FOO-0004-"):
            with self.subTest(text=text):
                self.assertIsNotNone(pattern.search(text))
        for text in ("TASK-FOO-00041", "SUBTASK-FOO-0004", "SUB-TASK-FOO-0004", "TASK-FOO-0004-notes.md",
                     "TASK-FOO-0004_notes.md"):
            with self.subTest(text=text):
                self.assertIsNone(pattern.search(text))

    def test_rows_nested_under_a_removed_epic_return_to_their_place(self):
        old = f"# Foo\n## Epics\n- {epic(1)}\n  - {epic(2)}\n- {epic(3)}\n\nA note.\n## Tasks\n"
        # EPIC-FOO-0004 is new and took over an epic with its child. EPIC-FOO-0005 is new below it.
        new = (f"# Foo\n## Epics\n- {epic(3)}\n\nA note.\n- {epic(4, ' New')}\n  - {epic(1)}\n"
               f"    - {epic(2)}\n  - {epic(5)}\n\n  Its note.\n## Tasks\n")
        self.assertEqual(_without_rows(new, old, [EpicId("EPIC-FOO-0004"), EpicId("EPIC-FOO-0005")]),
                         old.replace("A note.\n", "A note.\n\nIts note.\n"))

    def test_a_task_row_with_a_note_and_other_text_stay(self):
        row = "- [TASK-FOO-0004](../../all_tasks/TASK-FOO-0004.md)"
        text = f"## Tasks\n{row}\n{row} First thing to do\n- See TASK-FOO-0004\n"
        self.assertEqual(_without_rows(text, "", [TaskId("TASK-FOO-0004")]),
                         f"## Tasks\n{row} First thing to do\n- See TASK-FOO-0004\n")
        sprint = "- [SPRINT-FOO-0003](../../../all_sprints/SPRINT-FOO-0003.md) Third [OPEN]\n"
        self.assertEqual(_without_rows(f"# Backlog\n{sprint}", "# Backlog\n", [SprintId("SPRINT-FOO-0003")]),
                         "# Backlog\n")

    def test_histories_without_a_common_ancestor_keep_their_numbers(self):
        with TemporaryDirectory() as directory:
            repo = Path(directory).resolve()

            def git(*args):
                subprocess.run(["git", "-c", "user.name=Ana Silva", "-c", "user.email=ana@example.com", *args],
                               cwd=repo, check=True, capture_output=True)

            git("init", "-q", "-b", "master")
            git("config", "fusitask.trackingRoot", ".")
            card = repo / "all_tasks/TASK-FOO-0004.md"
            card.parent.mkdir()
            for branch in ("upstream", "master"):
                git("checkout", "-q", "--orphan", branch)
                card.write_text(f"{branch}\n", encoding="utf-8")
                git("add", "-A")
                git("commit", "-qm", branch)
            self.assertFalse(must_commit_first(repo, "upstream"))


if __name__ == "__main__":
    unittest.main()
