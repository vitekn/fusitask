from datetime import date
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from fusitask import __version__


REPOSITORY = Path(__file__).resolve().parents[1]
INIT = "product/git-store/fusitask/src/fusitask/__init__.py"
FILES = (INIT, "README.md", "CHANGELOG.md")


class PrepareReleaseTests(unittest.TestCase):
    def setUp(self):
        """Copy the script and this repository's versioned files, so that a change of their wording fails here."""
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for name in ("tools/prepare_release.py", *FILES):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            copyfile(REPOSITORY / name, self.root / name)

    def read(self):
        return {name: (self.root / name).read_text(encoding="utf-8") for name in FILES}

    def prepare(self, version):
        return subprocess.run([sys.executable, str(self.root / "tools/prepare_release.py"), version],
                              capture_output=True, text=True)

    def test_writes_the_version_and_dates_the_unreleased_changes(self):
        before = self.read()
        days = [date.today()]
        result = self.prepare("99.10.0")
        days.append(date.today())
        self.assertEqual(result.returncode, 0, result.stderr)
        after = self.read()
        self.assertEqual(after[INIT], before[INIT].replace(__version__, "99.10.0"))
        self.assertEqual(after["README.md"], before["README.md"].replace(__version__, "99.10.0"))
        self.assertIn(after["CHANGELOG.md"], [
            before["CHANGELOG.md"].replace("## Unreleased\n", f"## Unreleased\n\n## 99.10.0 ({day})\n")
            for day in days])

        # The heading stays, so the next release needs no other step.
        self.assertEqual(self.prepare("99.11.0").returncode, 0)
        self.assertRegex(self.read()["CHANGELOG.md"],
                         r"## Unreleased\n\n## 99\.11\.0 \(.+\)\n\n## 99\.10\.0 \(")

    def test_refuses_a_version_that_is_not_above_the_current_one(self):
        self.assertEqual(self.prepare("99.10.0").returncode, 0)
        before = self.read()
        for version in ("99.10.0", "99.9.0", "v99.11.0", "99.11", "99.11.0-rc1"):
            with self.subTest(version=version):
                result = self.prepare(version)
                self.assertEqual((result.returncode, result.stderr),
                                 (1, f"{version} is not a version above 99.10.0, such as 0.2.0\n"))
                self.assertEqual(self.read(), before)

    def test_writes_nothing_when_a_file_lacks_its_text(self):
        changelog = self.root / "CHANGELOG.md"
        changelog.write_text("# Changelog\n", encoding="utf-8")
        before = self.read()
        result = self.prepare("99.10.0")
        self.assertEqual((result.returncode, result.stderr),
                         (1, "CHANGELOG.md: expected '## Unreleased' once, found it 0 times\n"))
        self.assertEqual(self.read(), before)


if __name__ == "__main__":
    unittest.main()
