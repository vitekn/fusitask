import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

from git_directory import GitDirectory


_GUIDE = Path(__file__).resolve().parents[1] / "product/git-store/starter/docs/workflows.md"


class WorkflowGuideTests(unittest.TestCase):
    def test_the_report_script_counts_each_finished_task_in_the_week_it_last_became_done(self):
        section = _GUIDE.read_text(encoding="utf-8").split("\n## Make a report from the history\n")[1]
        script = re.search(r"^```python\n(.*?)^```$", section, re.DOTALL | re.MULTILINE)[1]
        with GitDirectory() as directory:
            tasks = Path(directory) / "tracking/all_tasks"
            tasks.mkdir(parents=True)
            # 2026-11-08 is a Sunday.
            for day, rows in (
                ("2026-11-08", {
                    "TASK-FOO-0001": "| FIELD_STATUS | TODO |",
                    "TASK-FOO-0002": "| FIELD_STATUS | DONE |",  # Created as DONE.
                    "TASK-FOO-0003": "| FIELD_STATUS | DONE |",
                    "TASK-FOO-0004": "| FIELD_STATUS | TODO |",
                    "TASK-FOO-0005": "{FIELD_STATUS}:{DONE}",
                }),
                ("2026-11-09", {
                    "TASK-FOO-0001": "| FIELD_STATUS | DONE |",
                    "TASK-FOO-0004": "| FIELD_STATUS | IN_PROGRESS |",
                    "TASK-FOO-0006": "| FIELD_STATUS | DONE |",
                }),
                ("2026-11-10", {
                    "TASK-FOO-0003": "| FIELD_STATUS | TODO |",  # Moved back and not finished again.
                    "TASK-FOO-0004": "| FIELD_STATUS | DONE |",  # Changed twice this week.
                    "TASK-FOO-0005": "| FIELD_STATUS | DONE |",  # Migrated, and finished the week before.
                    "TASK-FOO-0006": "| FIELD_STATUS | TODO |",
                }),
                ("2026-11-15", {"TASK-FOO-0006": "| FIELD_STATUS | DONE |"}),  # Finished twice this week.
            ):
                for task, row in rows.items():
                    (tasks / f"{task}.md").write_text(f"# Task\n\n## Fields\n\n{row}\n", encoding="utf-8")
                subprocess.run(["git", "-C", directory, "add", "."], check=True)
                subprocess.run(["git", "-C", directory, "-c", "user.name=Test", "-c", "user.email=test@example.com",
                                "commit", "-qm", "Update tasks"], check=True,
                               env={**os.environ, "GIT_AUTHOR_DATE": f"{day}T12:00:00+0000"})
            report = subprocess.run([sys.executable, "-c", script], cwd=tasks.parent, capture_output=True, text=True)
        self.assertEqual((report.returncode, report.stdout), (0, "2026-11-02 2\n2026-11-09 3\n"), report.stderr)


if __name__ == "__main__":
    unittest.main()
