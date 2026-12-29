from pathlib import Path
from git_directory import GitDirectory, TrackerDirectory
import unittest

from fusitask.card_changes import sync_card_changes
from fusitask.create_project import create_project
from fusitask.model.entity_ids import ProjectId, SprintId
from fusitask.model.object_storage import ObjectStorage


class CreateProjectTests(unittest.TestCase):
    def test_project_and_backlog_are_readable_from_the_store(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            project_dir = create_project(root, "demo")
            self.assertEqual(project_dir, root / "projects/DEMO")
            project = ObjectStorage(root).get_object(ProjectId("DEMO"))
            self.assertEqual(project.field_id.entity_id, project.id)
            self.assertEqual(project.field_short_name.project_short_name.normalized, "DEMO")
            self.assertEqual(project.active_sprints.get_target().sprints, [])
            self.assertEqual(project.completed_sprints.get_target().sprints, [])
            link, = project.backlog_sprints.get_target().sprints
            sprint = link.get_target()
            self.assertEqual(sprint.field_id.entity_id, SprintId("SPRINT-DEMO-0001"))
            self.assertEqual(sprint.field_state.state.normalized, "OPEN")
            self.assertEqual([sprint.groups["TODO"], sprint.groups["IN_PROGRESS"], sprint.groups["DONE"]], [[], [], []])
            link.normalize()
            self.assertEqual(link.normalized, link.original.get_text().strip())
            with self.assertRaises(FileExistsError):
                create_project(root, "DEMO")

    def test_backlog_sprint_has_a_group_per_configured_status(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            (root / "CONFIG/repository.md").write_text(
                '## Settings\n\n```json\n{"formatVersion": 1, "defaultBranch": "master", "configVersion": 1, "migrations": [], '
                '"taskWorkflow": {"values": ["BACKLOG", "DOING", "DONE"]}}\n```\n', encoding="utf-8")
            create_project(root, "DEMO")
            sprint = (root / "all_sprints/SPRINT-DEMO-0001.md").read_text(encoding="utf-8")
            self.assertTrue(sprint.endswith("## Tasks\n### BACKLOG\n### DOING\n### DONE\n"))
            self.assertEqual(list(ObjectStorage(root).get_object(SprintId("SPRINT-DEMO-0001")).groups),
                             ["BACKLOG", "DOING", "DONE"])

    def test_applying_the_new_project_leaves_its_files_as_written(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            create_project(root, "DEMO")
            files = sorted(path for path in root.rglob("*.md") if "CONFIG" not in path.parts)
            written = [path.read_bytes() for path in files]
            self.assertEqual(len(list(sync_card_changes(root))), 5)
            self.assertEqual([path.read_bytes() for path in files], written)

    def test_a_tracker_without_configuration_is_refused_before_writing(self):
        with GitDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, "the configuration directory is missing"):
                create_project(root, "DEMO")
            self.assertEqual(list(root.iterdir()), [root / ".git"])

    def test_existing_sprint_is_preserved(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            backlog = root / "all_sprints/SPRINT-DEMO-0001.md"
            backlog.parent.mkdir()
            backlog.write_text("# Existing sprint\n", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                create_project(root, "DEMO")
            self.assertEqual(backlog.read_text(encoding="utf-8"), "# Existing sprint\n")
            self.assertFalse((root / "projects/DEMO").exists())
