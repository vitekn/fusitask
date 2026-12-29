import ast
from graphlib import CycleError, TopologicalSorter
from importlib.util import resolve_name
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


_SOURCE = Path(__file__).resolve().parents[1] / "product/git-store/fusitask/src"


def import_graph(source):
    """Return the `fusitask` modules under `source` that each module imports, also for the type checker.

    Include the packages that contain an imported module, unless they also contain the importing one.
    """
    files = {}
    for path in sorted((source / "fusitask").rglob("*.py")):
        parts = path.relative_to(source).with_suffix("").parts
        files[".".join(parts[:-1] if parts[-1] == "__init__" else parts)] = path
    graph = {}
    for module, path in files.items():
        package = module if path.name == "__init__.py" else module.rpartition(".")[0]
        graph[module] = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.ImportFrom):
                continue
            target = resolve_name("." * node.level + (node.module or ""), package)
            names = {f"{target}.{alias.name}" for alias in node.names}
            # A name is a submodule, or else a member of the target module.
            imported = {name if name in files else target for name in names} & files.keys()
            while imported:
                graph[module] |= imported
                # Python runs the `__init__.py` of each containing package first.
                parents = {name.rpartition(".")[0] for name in imported} & files.keys()
                imported = {parent for parent in parents if not f"{package}.".startswith(f"{parent}.")}
    return graph


class ImportTests(unittest.TestCase):
    def test_modules_have_no_import_cycle(self):
        graph = import_graph(_SOURCE)
        self.assertIn("fusitask.model.entity_ids", graph["fusitask.model.fields"])
        # Raises CycleError with the modules of a cycle.
        TopologicalSorter(graph).prepare()

    def test_modules_import_only_the_standard_library_and_the_package(self):
        for path in sorted((_SOURCE / "fusitask").rglob("*.py")):
            imported = set()
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    imported |= {alias.name.partition(".")[0] for alias in node.names}
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    imported.add((node.module or "").partition(".")[0])
            with self.subTest(path=path.relative_to(_SOURCE)):
                self.assertLessEqual(imported, sys.stdlib_module_names | {"fusitask"})

    def test_finds_a_cycle_through_a_package_file(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "fusitask"
            (root / "model/base").mkdir(parents=True)
            for path, text in {
                "__init__.py": "", "settings.py": "from .model.base.leaf import Leaf",
                "model/__init__.py": "", "model/base/__init__.py": "", "model/base/leaf.py": "",
                "model/base/entity.py": "from ...settings import Settings",
            }.items():
                (root / path).write_text(text, encoding="utf-8")
            TopologicalSorter(import_graph(Path(directory))).prepare()
            (root / "model/base/__init__.py").write_text("from .entity import Entity", encoding="utf-8")
            with self.assertRaises(CycleError):
                TopologicalSorter(import_graph(Path(directory))).prepare()


if __name__ == "__main__":
    unittest.main()
