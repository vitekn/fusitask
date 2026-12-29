from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

_STARTER_CONFIG = Path(__file__).resolve().parents[1] / "product/git-store/starter/CONFIG"


class GitDirectory(TemporaryDirectory):
    """A temporary directory, named by its resolved path, holding an empty Git repository."""

    def __init__(self):
        """Create the directory and run `git init` in it."""
        super().__init__()
        self.name = str(Path(self.name).resolve())
        subprocess.run(["git", "init", "-q", self.name], check=True)


class TrackerDirectory(GitDirectory):
    """A `GitDirectory` holding a tracking root with the starter `CONFIG`."""

    def __init__(self, tracking_root: str = "."):
        """Create the repository and copy the starter `CONFIG` into its `tracking_root` subdirectory."""
        super().__init__()
        shutil.copytree(_STARTER_CONFIG, Path(self.name) / tracking_root / "CONFIG")
