from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "print_docstring.py"
SOURCE = '''
def top():
    """Top-level function."""


class Store:
    """A store."""

    def get(self):
        """Return an item.

        Raises:
            KeyError - no item
        """

    def put(self):
        pass


class Other:
    def get(self):
        """Other get."""
'''


class PrintDocstringTests(unittest.TestCase):
    def run_script(self, name):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "module.py"
            path.write_text(SOURCE, encoding="utf-8")
            return subprocess.run([sys.executable, str(SCRIPT), str(path), name], capture_output=True, text=True)

    def test_a_dotted_or_top_level_name_prints_its_docstring(self):
        result = self.run_script("Store.get")
        self.assertEqual((result.returncode, result.stdout), (0, "Return an item.\n\nRaises:\n    KeyError - no item\n"))
        self.assertEqual(self.run_script("top").stdout, "Top-level function.\n")

    def test_a_bare_method_name_prints_every_match_under_its_dotted_name(self):
        result = self.run_script("get")
        self.assertEqual((result.returncode, result.stdout),
                         (0, "Store.get:\nReturn an item.\n\nRaises:\n    KeyError - no item\n\nOther.get:\nOther get.\n"))

    def test_a_missing_name_or_docstring_exits_with_1(self):
        missing = self.run_script("Store.nope")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("no function or class named Store.nope", missing.stderr)
        undocumented = self.run_script("Store.put")
        self.assertEqual((undocumented.returncode, undocumented.stdout), (1, "Store.put has no docstring\n"))


if __name__ == "__main__":
    unittest.main()
