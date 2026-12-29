from datetime import datetime, timezone
import os
from pathlib import Path
import re
from git_directory import TrackerDirectory
import unittest

from fusitask.model.field_definition import FieldDefinition
from fusitask.model.base_types import DateTime, DocumentText, EntityText, TaskStatus
from fusitask.model.documents import (
    ActiveSprintList,
    BacklogSprintList,
    CompletedSprintList,
    Document,
    EpicCard,
    ProjectCard,
    SprintCard,
    TaskCard,
    UserCard,
)
from fusitask.model.entities import (
    ActiveSprintListEntity,
    BacklogSprintListEntity,
    CompletedSprintListEntity,
    EpicEntity,
    ProjectEntity,
    SprintEntity,
    TaskEntity,
    UserEntity,
)
from fusitask.model.entity_ids import (
    AccountId,
    EntityId,
    EpicId,
    FileId,
    ProjectId,
    SprintId,
    SprintListId,
    TaskId,
    UserId,
    create_id_from_path,
    directory_for_id_type,
)
from fusitask.model.errors import ParseError
from fusitask.model.fields import (
    Field,
    FieldName,
    FieldValue,
    IdField,
    SprintEndTimeField,
    TaskIdField,
    TaskStatusField,
    field_row,
    field_table,
)
from fusitask.model.custom_fields import CustomFields
from fusitask.model.list_items import list_items
from fusitask.model.object_storage import ObjectStorage
from fusitask.model.links import (
    EntityLink, EpicLink, EpicRelationshipLink, InSprintTaskLink, SprintLink, TaskLink, TaskRelationshipLink,
)
from fusitask.model.base.links_base import relative_link_path
from fusitask.model.sections import EpicTreeSection, FieldSection, LinkListSection, Section, create_sections


REVIEW_ONLY = FieldDefinition("enum", True, None, ("REVIEW",))


class ModelTypesTests(unittest.TestCase):
    def setUp(self):
        self.storage = ObjectStorage(Path.cwd())

    @staticmethod
    def _document_text(text: str) -> DocumentText:
        lines = list(enumerate(text.splitlines(keepends=True), start=1))
        return DocumentText("fixtures", "document.md", lines)

    def test_document_text_round_trips_and_slices_by_index(self):
        source = "Café\r\n\r\nmiddle\nlast"
        with TrackerDirectory() as directory:
            path = Path(directory) / "document.md"
            path.write_bytes(source.encode("utf-8"))
            document = DocumentText.from_file(path)

        self.assertEqual(document.get_text(), source)
        self.assertEqual(document.lines_count(), 4)
        self.assertEqual(list(document), [(1, "Café\r\n"), (2, "\r\n"), (3, "middle\n"), (4, "last")])
        self.assertEqual((document.path, document.filename), (directory, "document.md"))
        self.assertEqual(document.get_text(1, 3), "\r\nmiddle\n")
        self.assertEqual(document.get_lines(1, 3), [(2, "\r\n"), (3, "middle\n")])
        section = document.slice(1, -1)
        self.assertEqual(section.lines_count(), 3)
        self.assertEqual(list(section), [(2, "\r\n"), (3, "middle\n"), (4, "last")])
        self.assertEqual((section.path, section.filename), (document.path, document.filename))
        self.assertEqual(section.get_text(), "\r\nmiddle\nlast")
        self.assertEqual(section.get_lines(0, 1), [(2, "\r\n")])
        self.assertEqual(section.slice(1, -1).get_lines(0, -1), [(3, "middle\n"), (4, "last")])
        self.assertEqual(section.slice(0, 0).get_text(), "")
        self.assertEqual(section.slice(0, 0).lines_count(), 0)

    def test_parse_error_reports_the_original_document_lines(self):
        document = self._document_text("# Card\r\nfirst\r\nsecond")
        path = Path(document.path) / document.filename
        error = ParseError(document.slice(1, -1), r"FIELD_[A-Z]+")

        self.assertIsInstance(error, ValueError)
        self.assertEqual(
            str(error),
            f"\nfile: {path}\nline(s): 2 - 3\nfirst\r\nsecond\nmismatches the pattern: FIELD_[A-Z]+",
        )
        self.assertEqual((error.source.get_text(), error.expected, error.instruction),
                         ("first\r\nsecond", r"FIELD_[A-Z]+", None))
        names = error.stack.split(" -> ")
        self.assertEqual(names[-1], "ModelTypesTests.test_parse_error_reports_the_original_document_lines")
        self.assertLessEqual(len(names), 8)
        self.assertEqual(
            str(ParseError(document.slice(1, 2), "expected")),
            f"\nfile: {path}\nline(s): 2 - 2\nfirst\r\nmismatches the pattern: expected",
        )
        self.assertEqual(
            str(ParseError(document.slice(0, 0), "expected")),
            f"\nfile: {path}\nline(s): none\n\nmismatches the pattern: expected",
        )

    def test_section_parses_nested_headings_in_source_order(self):
        body = (
            "Intro\r\n## Description\r\nDetails\r\n"
            "## Tasks\r\n### DONE\r\nFinished\r\n### TODO\r\nOpen\r\n"
            "## Fields\r\n\r\n| Name | Value |\r\n| --- | --- |\r\n| FIELD_ID | PROJECT-TTRACK |\r\n"
        )
        structure = {"*": {"Fields": "*", "Tasks": {"TODO": "*", "DONE": "*"}, "Description": "*"}}
        text = self._document_text("#   Tracker  \r\n" + body)
        section = create_sections(text, structure, 1)["*"]

        self.assertEqual((section.header, section.level, section.body.get_text()), ("Tracker", 1, body))
        self.assertEqual(list(section.sections), ["Description", "Tasks", "Fields"])
        self.assertEqual(section.sections["Description"].body.get_text(), "Details\r\n")
        tasks = section.sections["Tasks"]
        self.assertEqual([(name, child.body.get_text()) for name, child in tasks.sections.items()], [
            ("DONE", "Finished\r\n"),
            ("TODO", "Open\r\n"),
        ])
        self.assertEqual(tasks.sections["TODO"].body.get_lines(0, -1), [(9, "Open\r\n")])
        fields = section.sections["Fields"].body
        self.assertEqual((fields.path, fields.filename), (text.path, text.filename))
        self.assertEqual(fields.get_lines(0, -1), [
            (11, "\r\n"), (12, "| Name | Value |\r\n"), (13, "| --- | --- |\r\n"),
            (14, "| FIELD_ID | PROJECT-TTRACK |\r\n"),
        ])

    def test_section_matches_headings_by_name_at_any_level_and_merges_peers(self):
        text = self._document_text("Preamble\n### Second\nB\n#### First\nNested text\n### First\nA")
        sections = create_sections(text, {"First": "*", "Second": "*"}, from_level=3)

        self.assertEqual([(name, child.level, child.body.get_text()) for name, child in sections.items()], [
            ("Second", 3, "B\n"),
            ("First", 3, "Nested text\nA"),
        ])
        # An undeclared heading still ends the section before it.
        leaf = create_sections(text, {"First": "*"}, 1)["First"]
        self.assertEqual((leaf.header, leaf.body.get_text(), leaf.sections), ("First", "Nested text\nA", {}))

    def test_section_wildcard_takes_the_first_heading_and_later_headings_become_siblings(self):
        text = self._document_text("##   First  \r\nIntro\r\n## Second\r\nDetails\r\n# Third")
        sections = create_sections(text, {"*": "*"}, 1)

        # Levels come from the declared nesting, not from the source heading.
        self.assertEqual([(name, child.header, child.level, child.body.get_text()) for name, child in sections.items()], [
            ("*", "First", 1, "Intro\r\n"),
            ("Second", "Second", 1, "Details\r\n"),
            ("Third", "Third", 1, ""),
        ])
        self.assertEqual(sections["*"].sections, {})

    def test_section_matches_named_siblings_independently(self):
        text = self._document_text("# Card\n### Second\nB\n## First\nA")
        root = create_sections(text, {"*": {"First": "*", "Second": "*"}}, 1)["*"]

        self.assertEqual([(name, child.body.get_text()) for name, child in root.sections.items()], [
            ("Second", "B\n"),
            ("First", "A"),
        ])

    def test_missing_sections_follow_the_declared_order(self):
        names = ["Fields", "Description", "Epics", "Depends on", "Sprints", "Comments"]
        root = create_sections(self._document_text("# Card\n"), {"*": dict.fromkeys(names, "*")}, 1)["*"]
        self.assertEqual(list(root.sections), names)

    def test_unknown_headings_end_known_sections_and_move_under_the_description(self):
        with TrackerDirectory() as directory:
            storage = ObjectStorage(Path(directory))
            identifier = TaskId("FOO-0001")
            path = storage.resolve_file_path(identifier)
            path.parent.mkdir()
            path.write_text(
                "# Card\n"
                "## Intro\nOverview\n"
                "## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n\n"
                "## Implementation\nDetails\n"
                "## Sprints\n### Active\nSPRINT-FOO-0001\n### Completed\nSPRINT-FOO-0002\n"
                "### Notes\nMore details\n",
                encoding="utf-8", newline="\n",
            )
            sections = storage.get_object(identifier).document.body["*"].sections

        self.assertEqual(sections["Description"].text.get_text(),
                         "### Intro\nOverview\n### Implementation\nDetails\n### Notes\nMore details\n")
        self.assertEqual(sections["Fields"].body.get_text(), field_table(["| FIELD_ID | TASK-FOO-0001 |"]))
        self.assertEqual([(name, child.body.get_text()) for name, child in sections["Sprints"].sections.items()], [
            ("Active", "SPRINT-FOO-0001\n"),
            ("Completed", "SPRINT-FOO-0002\n"),
            ("Backlog", ""),
        ])

    def test_field_builds_typed_id_from_a_document_line(self):
        line = self._document_text("| FIELD_ID | TASK-TTRACK-0008 |")
        parsed = Field(input_str=line)
        field = TaskIdField(input_str=line)

        self.assertIsInstance(field, IdField)
        self.assertIs(type(parsed.field_value), FieldValue)
        self.assertEqual(field.field_name, "FIELD_ID")
        self.assertIs(type(field.field_value), FieldValue)
        self.assertIsInstance(field.entity_id, TaskId)
        self.assertEqual(field.entity_id.id, "TASK-TTRACK-0008")
        with self.assertRaisesRegex(ValueError, "Invalid TaskId"):
            TaskIdField(self._document_text("| FIELD_ID | EPIC-TTRACK-0008 |"))
        with self.assertRaisesRegex(ValueError, "Invalid TaskId"):
            TaskIdField(self._document_text("| FIELD_ID | TASK-TTRACK-0000 |"))
        with self.assertRaisesRegex(ValueError, "Invalid TaskId"):
            TaskIdField(self._document_text("| FIELD_ID | |"))
        with self.assertRaises(TypeError):
            IdField(line)

    def test_id_field_checks_the_normalized_name(self):
        line = self._document_text("|  field_assignee  |TASK-TTRACK-0008|")
        self.assertEqual(Field(line).field_name, "FIELD_ASSIGNEE")

        with self.assertRaisesRegex(ParseError, "mismatches the pattern: FIELD_ID"):
            TaskIdField(line)
        field = TaskIdField(self._document_text("|field_id| TASK-TTRACK-0008 |"))
        self.assertEqual(field.field_name, "FIELD_ID")

    def test_entity_id_requires_a_concrete_type(self):
        with self.assertRaises(TypeError):
            EntityId("FOO")

    def test_entity_id_subclasses_validate_their_own_formats(self):
        for identifier_type, original, normalized, invalid in (
            (TaskId, " task-ttrack-0008 ", "TASK-TTRACK-0008", "task-ttrack-0000"),
            (EpicId, " epic-ttrack-0000 ", "EPIC-TTRACK-0000", "EPIC-TTRACK-00000"),
            (SprintId, " sprint-ttrack-0008 ", "SPRINT-TTRACK-0008", "SPRINT-TTRACK-0000"),
            (ProjectId, "PROJECT-ttrack", "PROJECT-TTRACK", "PROJECT-tr ack"),
            (UserId, "Ana_Silva_platform", "ANA_SILVA_PLATFORM", "Ana"),
            (UserId, "Éva-Mae_李_12", "ÉVA-MAE_李_12", "Éva Mae_李_12"),
        ):
            with self.subTest(identifier_type=identifier_type):
                identifier = identifier_type(original)
                self.assertEqual(identifier.id, normalized)
                with self.assertRaisesRegex(ValueError, identifier_type.__name__):
                    identifier_type(invalid)

    def test_task_epic_and_project_ids_accept_missing_prefixes(self):
        for identifier_type, original, normalized, invalid in (
            (TaskId, " ttrack 0008 ", "TASK-TTRACK-0008", "ttrack-0000"),
            (EpicId, " ttrack-0008 ", "EPIC-TTRACK-0008", "task-ttrack-0008"),
            (ProjectId, " ttrack ", "PROJECT-TTRACK", "ttrack-0008"),
        ):
            with self.subTest(identifier_type=identifier_type):
                self.assertEqual(identifier_type(original).id, normalized)
                self.assertEqual(identifier_type(normalized).id, normalized)
                with self.assertRaisesRegex(ValueError, identifier_type.__name__):
                    identifier_type(invalid)

    def test_create_entity_ids_from_canonical_paths(self):
        for filename, expected_type, expected_id in (
            ("all_tasks/TASK-FOO-10000.md", TaskId, "TASK-FOO-10000"),
            ("all_epics/EPIC-FOO-0000.md", EpicId, "EPIC-FOO-0000"),
            ("all_epics/EPIC-FOO-0001.md", EpicId, "EPIC-FOO-0001"),
            ("all_sprints/SPRINT-FOO-0001.md", SprintId, "SPRINT-FOO-0001"),
            ("projects/FOO/readme.md", ProjectId, "PROJECT-FOO"),
            ("projects/FOO/sprints/active.md", SprintListId, "SPRINTLIST-FOO-ACTIVE"),
            ("all_users/Ana_Silva.md", UserId, "ANA_SILVA"),
        ):
            with self.subTest(filename=filename):
                path = Path(filename)
                self.assertEqual(directory_for_id_type(expected_type), Path(path.parts[0]))
                for factory in (create_id_from_path, EntityId.from_path, expected_type.from_path):
                    identifier = factory(path)
                    self.assertIs(type(identifier), expected_type)
                    self.assertEqual(identifier.id, expected_id)
                    self.assertEqual(identifier.path, path.parent)
                    self.assertEqual(identifier.filename, path.name)

    def test_project_entity_ids_return_their_project_code(self):
        for identifier in (TaskId("TASK-B2B7-0012"), EpicId("b2b7-0000"), SprintId("SPRINT-B2B7-10000"),
                           ProjectId("b2b7"), SprintListId("SPRINTLIST-B2B7-ACTIVE")):
            with self.subTest(identifier=identifier.id):
                self.assertEqual(identifier.project_code, "B2B7")

    def test_file_id_has_no_fixed_directory(self):
        with self.assertRaisesRegex(ValueError, "FileId has no fixed directory"):
            directory_for_id_type(FileId)

    def test_entity_ids_reconstruct_filename_from_constructor_input(self):
        for identifier, filename in (
            (TaskId(" foo 0001 "), "all_tasks/TASK-FOO-0001.md"),
            (EpicId("foo-0001"), "all_epics/EPIC-FOO-0001.md"),
            (SprintId(" foo 0001 "), "all_sprints/SPRINT-FOO-0001.md"),
            (ProjectId("project-foo"), "projects/FOO/readme.md"),
            (UserId("Ana_Silva"), "all_users/Ana_Silva.md"),
        ):
            with self.subTest(filename=filename):
                path = Path(filename)
                self.assertEqual(identifier.path, path.parent)
                self.assertEqual(identifier.filename, path.name)
                self.assertEqual(create_id_from_path(path).id, identifier.id)

    def test_document_and_cards_read_the_expected_file(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            storage = ObjectStorage(root)
            for card_type, filename in (
                (TaskCard, "all_tasks/TASK-FOO-0001.md"),
                (EpicCard, "all_epics/EPIC-FOO-0001.md"),
                (lambda id, store: SprintCard(id, store, ("TODO", "IN_PROGRESS", "DONE")),
                 "all_sprints/SPRINT-FOO-0001.md"),
                (UserCard, "all_users/Ana_Silva.md"),
                (ProjectCard, "projects/FOO/readme.md"),
            ):
                with self.subTest(filename=filename):
                    entity_id = create_id_from_path(Path(filename))
                    path = root / filename
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(f"# Example\n\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | {entity_id.id} |\n", encoding="utf-8")

                    card = card_type(entity_id, storage)
                    document = Document(storage.resolve_file_path(entity_id), storage.changed_lines, {"*": {"Fields": "*"}})
                    self.assertEqual(entity_id.path, Path(filename).parent)
                    for parsed in (document, card):
                        self.assertEqual(parsed.file_path, path)
                        self.assertEqual(Path(parsed.path) / parsed.filename, path)
                        self.assertEqual(parsed.body["*"].header, "Example")

    def test_user_card_uses_full_name_and_profile_sections(self):
        with TrackerDirectory() as directory:
            user_id = UserId("Ana_Silva_platform")
            storage = ObjectStorage(Path(directory))
            path = storage.resolve_file_path(user_id)
            path.parent.mkdir()
            profile = "# Ana Silva\n\n## About\nProfile description.\n"
            path.write_text(profile, encoding="utf-8", newline="\n")
            card = UserCard(user_id, storage)
            self.assertEqual(card.body["*"].header, "Ana Silva")
            self.assertEqual(card.get_fields().parsed_fields, [])
            self.assertEqual(card.epic_section.parsed_links, [])
            self.assertEqual(card.task_section.parsed_links, [])
            card.normalize()
            self.assertEqual(card.normalized, profile + "## Fields\n## Epics\n## Tasks\n")

            fields = "## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | Ana_Silva_platform |\n"
            epics = "## Epics\n- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)\n"
            tasks = "## Tasks\n- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md)\n"
            path.write_text(profile + tasks + fields + epics, encoding="utf-8", newline="\n")
            card = UserCard(user_id, storage)
            self.assertIs(card.get_fields(), card.field_section)
            field, = card.field_section.parsed_fields
            epic, = card.epic_section.parsed_links
            task, = card.task_section.parsed_links
            self.assertEqual(field.field_value.normalized, "Ana_Silva_platform")
            self.assertIs(type(epic), EpicLink)
            self.assertEqual(epic.label, EpicId("FOO-0001"))
            self.assertEqual(task.label, TaskId("FOO-0001"))
            card.normalize()
            self.assertEqual(card.normalized, profile + fields + epics + tasks)

    def test_user_entity_writes_profile_fields_and_links(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            user_id = UserId("Ana_Silva_platform")
            storage = ObjectStorage(root)
            path = storage.resolve_file_path(user_id)
            path.parent.mkdir()
            profile = "# Ana Silva\n\n## About\nProfile description.\n"
            source = (
                profile + "## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_TEAM | Platform |\n\n"
                "## Epics\n- [EPIC-FOO-0001](stale.md)\n"
                "## Tasks\n- [TASK-FOO-0001](stale.md) Old title\n"
            )
            path.write_text(source, encoding="utf-8")
            user = storage.get_object(user_id)
            self.assertIsInstance(user, UserEntity)
            self.assertEqual(user.field_id.field_value.normalized, "Ana_Silva_platform")
            self.assertEqual([link.label for link in user.epics], [EpicId("FOO-0001")])
            self.assertEqual([link.label for link in user.tasks], [TaskId("FOO-0001")])
            with self.assertRaisesRegex(ParseError, "an existing card"):
                user.write()
            self.assertEqual(path.read_text(encoding="utf-8"), source)

            task = root / "all_tasks/TASK-FOO-0001.md"
            task.parent.mkdir()
            task.write_text("# Ship the pilot\n", encoding="utf-8")
            expected = (
                profile + "## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | Ana_Silva_platform |\n| FIELD_TEAM | Platform |\n\n"
                "## Epics\n- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)\n"
                "## Tasks\n- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Ship the pilot\n"
            )
            for _ in range(2):
                user.write()
                self.assertEqual(path.read_text(encoding="utf-8"), expected)
            self.assertEqual(UserEntity(user_id, storage).field_id.entity_id.filename, user_id.filename)

            path.write_text(expected.replace("| Ana_Silva_platform |", "| ANA_SILVA_PLATFORM |"), encoding="utf-8")
            with self.assertRaisesRegex(ParseError, r"FIELD_ID matching Ana_Silva_platform\.md"):
                UserEntity(user_id, storage).check()

    def test_project_sprint_lists_read_their_own_files(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            storage = ObjectStorage(root)
            project_id = ProjectId("foo")
            sprint_dir = root / project_id.path / "sprints"
            sprint_dir.mkdir(parents=True)
            for list_type, filename in (
                (ActiveSprintList, "active.md"),
                (BacklogSprintList, "backlog.md"),
                (CompletedSprintList, "completed.md"),
            ):
                with self.subTest(filename=filename):
                    path = sprint_dir / filename
                    path.write_text(f"# {path.stem}\n", encoding="utf-8")
                    list_id = SprintListId.from_path(path.relative_to(root))
                    for identifier in (project_id, list_id):
                        with self.subTest(identifier=identifier.id):
                            document = list_type(identifier, storage)
                            self.assertEqual(document.file_path, path)
                            self.assertEqual(document.body["*"].header, path.stem)

    def test_sprint_list_rejects_an_id_for_another_kind(self):
        with self.assertRaisesRegex(ValueError, "ActiveSprintList requires active.md, got backlog.md"):
            ActiveSprintList(SprintListId("FOO-backlog"), self.storage)

    def test_project_links_load_and_write_each_sprint_list_independently(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            project_id = ProjectId("FOO")
            project_path = root / project_id.path / project_id.filename
            project_path.parent.mkdir(parents=True)
            project_path.write_text("# Project\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_SHORTNAME | FOO |\n", encoding="utf-8")
            # From the parent folder, since Windows has no relative path from the checkout to a folder on another drive.
            self.addCleanup(os.chdir, Path.cwd())
            os.chdir(root.parent)
            storage = ObjectStorage(tracking_root=Path(root.name))
            project = storage.get_object(ProjectId("FOO"))
            with self.assertRaisesRegex(ParseError, "an existing card"):
                project.active_sprints.get_target()

            list_dir = project_path.parent / "sprints"
            list_dir.mkdir()
            for number, name in enumerate(("active", "backlog", "completed"), start=1):
                (list_dir / f"{name}.md").write_text(f"# {name}\nSPRINT-FOO-{number:04d}\n", encoding="utf-8")
            project.write()

            sprint_dir = root / "all_sprints"
            sprint_dir.mkdir()
            project_text = project_path.read_bytes()
            for number, (link, entity_type, name, state) in enumerate((
                (project.active_sprints, ActiveSprintListEntity, "active", "RUNNING"),
                (project.backlog_sprints, BacklogSprintListEntity, "backlog", "OPEN"),
                (project.completed_sprints, CompletedSprintListEntity, "completed", "CLOSED"),
            ), start=1):
                with self.subTest(name=name):
                    path = list_dir / f"{name}.md"
                    sprint_id = f"SPRINT-FOO-{number:04d}"
                    self.assertEqual(path.read_text(encoding="utf-8"), f"# {name}\n{sprint_id}\n")
                    target = link.get_target()
                    self.assertIs(type(target), entity_type)
                    self.assertIs(link.get_target(), target)
                    self.assertEqual([sprint.label.id for sprint in target.sprints], [sprint_id])
                    self.assertEqual(target.document.file_path.resolve(), path)
                    self.assertIs(storage.get_object(link.label), target)
                    self.assertIs(target.store, storage)
                    sprint_path = sprint_dir / f"{sprint_id}.md"
                    sprint_text = f"# Pilot\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | {state} |\n"
                    sprint_path.write_text(sprint_text, encoding="utf-8")
                    self.assertIs(target.sprints[0].get_target(), storage.get_object(SprintId(sprint_id)))
                    target.write()
                    target.write()
                    self.assertEqual(
                        path.read_text(encoding="utf-8"),
                        f"# {name}\n- [{sprint_id}](../../../all_sprints/{sprint_id}.md) Pilot [{state}]\n",
                    )
                    self.assertEqual(sprint_path.read_text(encoding="utf-8"), sprint_text)
            self.assertEqual(project_path.read_bytes(), project_text)

    def test_entity_link_resolves_its_written_path_from_the_document(self):
        storage = ObjectStorage(Path("tracker"))
        for row, expected in (
            ("- [Jörg_Silva](./../../../all_users/J%c3%b6rg_Silva.md)", "all_users/Jörg_Silva.md"),
            ("[SPRINT-FOO-0001](../../../../all_sprints/SPRINT-FOO-0001.md)", ""),
            ("[TASK-FOO-0001]()", ""),
            ("- SPRINT-FOO-0001", None),
        ):
            with self.subTest(row=row):
                source = DocumentText.from_text(row, "tracker/projects/FOO/sprints", "active.md")
                link = EntityLink(source, SprintId("FOO-0001"), storage)
                self.assertEqual(link.container_relative_path, "projects/FOO/sprints")
                self.assertEqual(link.written_path(), expected)

    def test_entity_link_resolves_the_paths_it_writes_in_each_markdown_form(self):
        path = relative_link_path(UserId("Jörg_Silva"), "projects/FOO/sprints")
        self.assertEqual(path, "../../../all_users/J%C3%B6rg_Silva.md")
        for destination, expected in (
            (path, "all_users/Jörg_Silva.md"),
            (f"<{path}>", "all_users/Jörg_Silva.md"),
            (path.replace("_", r"\_"), "all_users/Jörg_Silva.md"),
            (f"<{path}>".replace("_", r"\_"), "all_users/Jörg_Silva.md"),
            (f'{path} "Title"', ""),
            (f"<{path}", ""),
            ("<>", ""),
        ):
            with self.subTest(destination=destination):
                source = DocumentText.from_text(f"- [Jörg_Silva]({destination})\n", "tracker/projects/FOO/sprints", "active.md")
                self.assertEqual(EntityLink(source, UserId("Jörg_Silva"), ObjectStorage(Path("tracker"))).written_path(), expected)

    def test_task_link_rebuilds_from_the_first_task_id_and_target_title(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            storage = ObjectStorage(root)
            source_dir = str(root / "all_sprints")
            source = DocumentText.from_text("task-foo-10000", source_dir, "SPRINT-FOO-0001.md")
            draft_link = TaskLink(source, storage)
            self.assertEqual(draft_link.normalized, source.get_text())
            with self.assertRaisesRegex(ParseError, "an existing card"):
                draft_link.normalize()

            path = root / "all_tasks/TASK-FOO-10000.md"
            path.parent.mkdir()
            path.write_text("# Ship the pilot\n", encoding="utf-8")
            stale_source = DocumentText.from_text(
                "- [TASK-FOO-10000](TASK-FOO-0002.md) Old title", source_dir, "SPRINT-FOO-0001.md",
            )
            expected = "- [TASK-FOO-10000](../all_tasks/TASK-FOO-10000.md) Ship the pilot"
            for link in (draft_link, TaskLink(stale_source, storage)):
                with self.subTest(row=link.original.get_text()):
                    link.normalize()
                    self.assertEqual(link.normalized, expected)
                    self.assertEqual(link.title, "Ship the pilot")
                    target = link.get_target()
                    self.assertIsInstance(target, TaskEntity)
                    self.assertIs(target, storage.get_object(link.label))
                    self.assertIs(link.get_target(), target)

            source = DocumentText(source_dir, "SPRINT-FOO-0001.md", [(8, "TASK-FOO-0000")], set())
            with self.assertRaisesRegex(ParseError, r"line\(s\): 8 - 8"):
                TaskLink(source, storage)

    def test_sprint_task_link_rebuilds_the_destination_when_refreshing_the_title(self):
        with TrackerDirectory() as directory:
            storage = ObjectStorage(Path(directory))
            task_path = storage.resolve_file_path(TaskId("FOO-0001"))
            task_path.parent.mkdir()
            task_path.write_text("# Ship the pilot\n", encoding="utf-8")
            row = "- [TASK-FOO-0001](./../all_tasks/TASK-FOO-0001.md) Old title Assignee:[Ana_Silva]"
            source = DocumentText.from_text(row, str(Path(directory) / "all_sprints"), "SPRINT-FOO-0002.md")
            link = InSprintTaskLink(source, storage)

            self.assertEqual(link.container_relative_path, "all_sprints")
            link.normalize()
            self.assertEqual(
                link.normalized,
                "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Ship the pilot Assignee:[Ana_Silva]",
            )

    def test_links_from_task_id_use_the_containing_entity(self):
        with TrackerDirectory() as directory:
            storage = ObjectStorage(Path(directory))
            task_id = TaskId("FOO-0001")
            task_path = storage.resolve_file_path(task_id)
            task_path.parent.mkdir()
            task_path.write_text("# Ship the pilot\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | Ana_Silva |\n", encoding="utf-8")
            sprint_id = SprintId("FOO-0001")
            sprint_path = storage.resolve_file_path(sprint_id)
            sprint_path.parent.mkdir()
            sprint_path.write_text("# Pilot sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n", encoding="utf-8")
            sprint = storage.get_object(sprint_id)

            plain = TaskLink.from_task_id(task_id, sprint)
            expected = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Ship the pilot"
            self.assertEqual(plain.normalized, expected)
            task = plain.get_target()
            self.assertEqual(
                InSprintTaskLink.get_sprint_row_text(task_id, sprint.id.path, task.document.title, ""),
                expected + " Assignee:[]",
            )
            self.assertEqual(
                TaskLink.get_normalized_text(task_id, task.id.path, task.document.title),
                "- [TASK-FOO-0001](TASK-FOO-0001.md) Ship the pilot",
            )
            sprint.move_task_to_status(task.id, "TODO")
            assigned, = sprint.groups["TODO"]
            self.assertEqual(assigned.normalized, expected + " Assignee:[Ana_Silva]")
            for link in (plain, assigned):
                self.assertIs(link.store, sprint.store)
                self.assertEqual(Path(link.original.path) / link.original.filename, sprint_path)

    def test_task_relationship_link_reads_how_before_the_id(self):
        with TrackerDirectory() as directory:
            task_dir = Path(directory) / "all_tasks"
            storage = ObjectStorage(Path(directory))
            task_dir.mkdir()
            (task_dir / "TASK-FOO-0001.md").write_text("# Ship the pilot\n", encoding="utf-8")
            for row, how in (
                ("BLOCKED TASK-FOO-0001", "is blocked by"),
                ("- is cloned by [TASK-FOO-0001](stale.md) blocks", "is cloned by"),
                ("duplicates TASK-FOO-0001", "duplicates"),
                ("- relates to [TASK-FOO-0001]", "relates to"),
            ):
                with self.subTest(row=row):
                    source = DocumentText.from_text(row, str(task_dir), "TASK-FOO-0002.md")
                    link = TaskRelationshipLink(source, storage)
                    self.assertEqual(link.how, how)
                    self.assertEqual(link.label, TaskId("FOO-0001"))
                    link.normalize()
                    self.assertEqual(link.normalized, f"- {how} [TASK-FOO-0001](TASK-FOO-0001.md) Ship the pilot")

            for row in ("TASK-FOO-0001 blocks", "unblocked TASK-FOO-0001", "blocks clones TASK-FOO-0001"):
                with self.subTest(row=row):
                    source = DocumentText.from_text(row, str(task_dir), "TASK-FOO-0002.md")
                    with self.assertRaisesRegex(ParseError, "one task relationship before the task ID: is blocked by, "
                                                            "blocks, duplicates, is duplicated by, clones, "
                                                            "is cloned by, relates to$"):
                        TaskRelationshipLink(source, storage)

    def test_task_reads_and_writes_epic_links_in_member_order(self):
        with TrackerDirectory() as directory:
            storage = ObjectStorage(Path(directory))
            task_id = TaskId("FOO-0001")
            path = storage.resolve_file_path(task_id)
            path.parent.mkdir()
            path.write_text(
                "# Task\n## Description\nContext.\n## Epics\n"
                "- EPIC-FOO-0001\n- [EPIC-FOO-0002](stale.md)\n## Depends on\n",
                encoding="utf-8",
            )
            task = TaskEntity(task_id, storage)
            self.assertIs(task.epics, task.document.epic_section.parsed_links)
            self.assertEqual([link.label.id for link in task.epics], ["EPIC-FOO-0001", "EPIC-FOO-0002"])
            task.epics.reverse()
            task.write()

            self.assertIn(
                "## Description\nContext.\n## Epics\n"
                "- [EPIC-FOO-0002](../all_epics/EPIC-FOO-0002.md)\n"
                "- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)\n## Depends on\n",
                path.read_text(encoding="utf-8"),
            )

    def test_task_writes_dependency_links_in_member_order(self):
        with TrackerDirectory() as directory:
            task_id = TaskId("FOO-0001")
            storage = ObjectStorage(Path(directory))
            path = storage.resolve_file_path(task_id)
            path.parent.mkdir()
            source = (
                "# Source task\n\n## Depends on\n\n"
                "- duplicates [TASK-FOO-0002](stale.md) Old title\n"
                "- [TASK-FOO-0003](TASK-FOO-0003.md)\n"
                "- prerequisite TASK-FOO-0004\n"
            )
            path.write_text(source, encoding="utf-8")
            task = TaskEntity(task_id, storage)
            self.assertEqual([link.how for link in task.depends_on], ["duplicates", "is blocked by", "is blocked by"])
            with self.assertRaisesRegex(ParseError, "an existing card"):
                task.write()
            self.assertEqual(path.read_text(encoding="utf-8"), source)

            (path.parent / "TASK-FOO-0002.md").write_text("# Original task\n", encoding="utf-8")
            (path.parent / "TASK-FOO-0003.md").write_text("# First prerequisite\n", encoding="utf-8")
            (path.parent / "TASK-FOO-0004.md").write_text("# Second prerequisite\n", encoding="utf-8")
            task.depends_on.reverse()
            expected = (
                "## Depends on\n"
                "- is blocked by [TASK-FOO-0004](TASK-FOO-0004.md) Second prerequisite\n"
                "- is blocked by [TASK-FOO-0003](TASK-FOO-0003.md) First prerequisite\n"
                "- duplicates [TASK-FOO-0002](TASK-FOO-0002.md) Original task\n"
            )
            for _ in range(2):
                task.write()
                self.assertEqual(path.read_text(encoding="utf-8").count(expected), 1)
            self.assertEqual(TaskEntity(task_id, storage).depends_on, task.depends_on)

    def test_task_reads_and_writes_each_sprint_section(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            storage = ObjectStorage(root)
            task_id = TaskId("FOO-0001")
            path = storage.resolve_file_path(task_id)
            path.parent.mkdir()
            source = (
                "# Task\n\n## Sprints\n"
                "### Backlog\nSPRINT-FOO-0004\n"
                "### Active\nSPRINT-FOO-0001\n- [SPRINT-FOO-0002](stale.md) Old title [OPEN]\n"
                "### Completed\n- [SPRINT-FOO-0003](../all_sprints/SPRINT-FOO-0003.md)\n"
            )
            path.write_text(source, encoding="utf-8")
            task = TaskEntity(task_id, storage)
            self.assertEqual([link.label.id for link in task.active_sprints], ["SPRINT-FOO-0001", "SPRINT-FOO-0002"])
            self.assertEqual([link.label.id for link in task.completed_sprints], ["SPRINT-FOO-0003"])
            self.assertEqual([link.label.id for link in task.backlog_sprints], ["SPRINT-FOO-0004"])
            with self.assertRaisesRegex(ParseError, "an existing card"):
                task.write()
            self.assertEqual(path.read_text(encoding="utf-8"), source)

            sprint_dir = root / "all_sprints"
            sprint_dir.mkdir()
            for number, (title, state) in enumerate(
                [("First", "RUNNING"), ("Second", "RUNNING"), ("Closed", "CLOSED"), ("Planned", "OPEN")], 1,
            ):
                (sprint_dir / f"SPRINT-FOO-{number:04}.md").write_text(
                    f"# {title}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | {state} |\n", encoding="utf-8",
                )
            task.active_sprints.reverse()
            expected = (
                "## Sprints\n"
                "### Active\n"
                "- [SPRINT-FOO-0002](../all_sprints/SPRINT-FOO-0002.md) Second [RUNNING]\n"
                "- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) First [RUNNING]\n"
                "### Completed\n- [SPRINT-FOO-0003](../all_sprints/SPRINT-FOO-0003.md) Closed [CLOSED]\n"
                "### Backlog\n- [SPRINT-FOO-0004](../all_sprints/SPRINT-FOO-0004.md) Planned [OPEN]\n"
            )
            for _ in range(2):
                task.write()
                self.assertEqual(path.read_text(encoding="utf-8").count(expected), 1)

    def test_sprint_link_rebuilds_from_the_first_numbered_id(self):
        expected = "- [SPRINT-FOO-10000](../../../all_sprints/SPRINT-FOO-10000.md) Release pilot [RUNNING]"
        with TrackerDirectory() as directory:
            root = Path(directory)
            storage = ObjectStorage(root)
            path = root / "all_sprints/SPRINT-FOO-10000.md"
            path.parent.mkdir()
            path.write_text("# Release pilot\n\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n", encoding="utf-8")
            for row in (
                "sprint-foo-10000",
                "- [SPRINT-FOO-10000]",
                "[SPRINT-FOO-10000](../../../all_sprints/SPRINT-FOO-0002.md) Old title [OPEN]",
                "See SPRINT-FOO-10000 or SPRINT-FOO-0002",
                expected,
            ):
                with self.subTest(row=row):
                    source = DocumentText.from_text(row, str(root / "projects/FOO/sprints"), "active.md")
                    link = SprintLink(source, storage)
                    self.assertEqual(link.label, SprintId("FOO-10000"))
                    self.assertEqual(link.container_relative_path, "projects/FOO/sprints")
                    link.normalize()
                    link.normalize()
                    self.assertEqual(link.normalized, expected)
                    self.assertIs(link.original, source)

        for row in ("FOO-FIRST", "SPRINT-FOO-0000", "SPRINT-FOO-00001", "XSPRINT-FOO-0001", "SPRINT-FOO-0001X"):
            with self.subTest(row=row):
                source = DocumentText("tracker/projects/FOO/sprints", "active.md", [(8, row)], set())
                with self.assertRaisesRegex(ParseError, r"line\(s\): 8 - 8"):
                    SprintLink(source, self.storage)

    def test_links_load_and_cache_the_target(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            storage = ObjectStorage(root)
            source = DocumentText.from_text(
                "SPRINT-FOO-0001", str(root / "projects/FOO/sprints"), "active.md",
            )
            entity_link = EntityLink(source, SprintId("FOO-0001"), storage)
            sprint_link = SprintLink(source, storage)
            self.assertEqual(sprint_link.normalized, source.get_text())
            with self.assertRaisesRegex(ParseError, "an existing card"):
                entity_link.get_target()
            with self.assertRaisesRegex(ParseError, "an existing card"):
                sprint_link.normalize()

            path = root / "all_sprints/SPRINT-FOO-0001.md"
            path.parent.mkdir()
            path.write_text("# Sprint\n", encoding="utf-8")
            sprint_link.normalize()
            self.assertIs(sprint_link.get_target(), entity_link.get_target())
            for link in (sprint_link, entity_link):
                target = link.get_target()
                self.assertIsInstance(target, SprintEntity)
                self.assertEqual(target.document.file_path, path)
                self.assertIs(link.get_target(), target)
                self.assertIs(target, storage.get_object(link.label))
                self.assertEqual(link.label.path, Path("all_sprints"))

    def test_epic_writes_task_links_in_member_order(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            storage = ObjectStorage(root)
            epic_id = EpicId("FOO-0001")
            path = storage.resolve_file_path(epic_id)
            path.parent.mkdir()
            source = "# Epic\n\n## Tasks\n\nTASK-FOO-0001\n- [TASK-FOO-0002](stale.md) Old title\n"
            path.write_text(source, encoding="utf-8")
            epic = EpicEntity(epic_id, storage)
            self.assertEqual([task.label.id for task in epic.tasks], ["TASK-FOO-0001", "TASK-FOO-0002"])
            with self.assertRaisesRegex(ParseError, "an existing card"):
                epic.write()
            self.assertEqual(path.read_text(encoding="utf-8"), source)

            tasks = root / "all_tasks"
            tasks.mkdir()
            (tasks / "TASK-FOO-0001.md").write_text("# First task\n", encoding="utf-8")
            (tasks / "TASK-FOO-0002.md").write_text("# Second task\n", encoding="utf-8")
            epic.tasks.reverse()
            expected = (
                "## Tasks\n"
                "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Second task\n"
                "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) First task\n"
            )
            for _ in range(2):
                epic.write()
                self.assertEqual(path.read_text(encoding="utf-8").count(expected), 1)

    def test_epic_writes_relationship_links_and_legacy_child_links(self):
        with TrackerDirectory() as directory:
            epic_id = EpicId("FOO-0001")
            storage = ObjectStorage(Path(directory))
            path = storage.resolve_file_path(epic_id)
            path.parent.mkdir()
            with self.assertRaisesRegex(ParseError, "one epic relationship before the epic ID: has parent, "
                                                    "is blocked by, blocks, duplicates, is duplicated by, clones, "
                                                    "is cloned by, relates to, or none for a child$"):
                EpicRelationshipLink(DocumentText.from_text("blocks clones EPIC-FOO-0002"), storage)
            source = (
                "# Epic\n\n## Linked epics\n"
                "- blocked [EPIC-FOO-0002](stale.md) Old title\n"
                "- [EPIC-FOO-0003](EPIC-FOO-0003.md)\n"
            )
            path.write_text(source, encoding="utf-8")
            epic = EpicEntity(epic_id, storage)
            relationship, child = epic.linked_epics
            self.assertIsInstance(relationship, EpicRelationshipLink)
            self.assertEqual(relationship.how, "is blocked by")
            self.assertIsNone(child.how)
            with self.assertRaisesRegex(ParseError, "an existing card"):
                epic.write()
            self.assertEqual(path.read_text(encoding="utf-8"), source)

            (path.parent / "EPIC-FOO-0002.md").write_text("# Pilot rollout\n", encoding="utf-8")
            (path.parent / "EPIC-FOO-0003.md").write_text("# Child epic\n", encoding="utf-8")
            epic.write()
            self.assertIn(
                "## Linked epics\n"
                "- is blocked by [EPIC-FOO-0002](EPIC-FOO-0002.md) Pilot rollout\n"
                "- [EPIC-FOO-0003](EPIC-FOO-0003.md)\n",
                path.read_text(encoding="utf-8"),
            )
            self.assertEqual(EpicEntity(epic_id, storage).linked_epics, [relationship, child])

    def epic_parents(self, text, storage):
        """Return the parent of each epic row in `text`, by the last digit of the IDs."""
        tree = EpicTreeSection(create_sections(DocumentText.from_text(text), {"*": "*"}, 1)["*"], storage)
        return {link.label.id[-1]: link.parent and link.parent.id[-1] for link in tree.parsed_links}

    def test_project_epic_rows_take_the_parent_that_markdown_renders(self):
        with TrackerDirectory() as directory:
            storage = ObjectStorage(Path(directory))
            for text, parents in (
                ("- EPIC-FOO-0001\n  - EPIC-FOO-0002\n    - EPIC-FOO-0003\n  - EPIC-FOO-0004\n- EPIC-FOO-0005\n",
                 {"1": None, "2": "1", "3": "2", "4": "1", "5": None}),
                ("* EPIC-FOO-0001\n\n\t+ EPIC-FOO-0002\n\n\t\t- EPIC-FOO-0003\n", {"1": None, "2": "1", "3": "2"}),
                ("1. EPIC-FOO-0001\n   - EPIC-FOO-0002\n", {"1": None, "2": "1"}),
                # An item without an epic passes its own parent on.
                ("- EPIC-FOO-0001\n  - Later\n    - EPIC-FOO-0002\n- Other\n  - EPIC-FOO-0003\n",
                 {"1": None, "2": "1", "3": None}),
                # One space is not enough to nest under a bullet.
                ("- EPIC-FOO-0001\n - EPIC-FOO-0002\n", {"1": None, "2": None}),
                ("About EPIC-FOO-0001.\n\n> - EPIC-FOO-0002\n\n```\n- EPIC-FOO-0003\n```\n- Text\n  EPIC-FOO-0004\n", {}),
                # A code block in an item, one cut off by the end of its item, and a row indented as code.
                ("- EPIC-FOO-0001\n  ```\n  - EPIC-FOO-0002\n  ```\n  - EPIC-FOO-0003\n", {"1": None, "3": "1"}),
                ("- EPIC-FOO-0001\n  ```\n- EPIC-FOO-0002\n  - EPIC-FOO-0003\n", {"1": None, "2": None, "3": "2"}),
                ("- EPIC-FOO-0001\n\n      - EPIC-FOO-0002\n  - EPIC-FOO-0003\n", {"1": None, "3": "1"}),
                ("<!--\n- EPIC-FOO-0001\n-->\n- EPIC-FOO-0002\n", {"2": None}),
                # A code block and a comment that start on an item's own line.
                ("- ```\n  - EPIC-FOO-0001\n  ```\n- <!--\n  - EPIC-FOO-0002\n  -->\n  - EPIC-FOO-0003\n", {"3": None}),
                # A note directly below a row belongs to it, and one after a blank line ends the list.
                ("- EPIC-FOO-0001\nNote\n  - EPIC-FOO-0002\n", {"1": None, "2": "1"}),
                ("- EPIC-FOO-0001\n\nNote\n  - EPIC-FOO-0002\n", {"1": None, "2": None}),
                # Only 1 can start a numbered list directly below a note, but any number below a quote or a heading.
                ("Note\n2. EPIC-FOO-0001\n1. EPIC-FOO-0002\n", {"2": None}),
                ("> Note\n2. EPIC-FOO-0001\n", {"1": None}),
                ("Note\n===\n2. EPIC-FOO-0002\n", {"2": None}),
            ):
                with self.subTest(text=text):
                    self.assertEqual(self.epic_parents(f"# Epics\n{text}", storage), parents)

    def test_list_items_give_the_lines_and_depth_of_each_item(self):
        for text, items in (
            ("Note\n- One\n  more\n\n  1. Two\n- Three\n\nNote\n", [(1, 5, 0), (4, 5, 1), (5, 7, 0)]),
            # An empty item takes the lines nested directly below it, and none after a blank line.
            ("-\n  - One\n", [(0, 2, 0), (1, 2, 1)]),
            ("-\n\n  - One\n", [(0, 2, 0), (2, 3, 0)]),
            # The second marker is the text of the first item.
            ("- - One\n  - Two\n", [(0, 2, 0), (1, 2, 1)]),
            ("* * *\n- - -\n", []),
        ):
            with self.subTest(text=text):
                self.assertEqual(list_items(DocumentText.from_text(text)), items)

    def test_placing_an_epic_row_moves_it_with_its_nested_lines(self):
        with TrackerDirectory() as directory:
            storage = ObjectStorage(Path(directory))
            a, b, c, d = (f"EPIC-FOO-000{number}" for number in (1, 2, 3, 4))
            for text, child, parent, expected in (
                # The row follows the parent's nested rows, and its own lines move with it.
                (f"- {a}\n  - {b}\n\nNote.\n\n- {c}\n  more\n  - {d}\n", c, a,
                 f"- {a}\n  - {b}\n  - {c}\n    more\n    - {d}\n\nNote.\n\n"),
                (f"- {a}\n- {b}\n  - {c}\n\n- {d}\n", a, c, f"- {b}\n  - {c}\n    - {a}\n\n- {d}\n"),
                (f"- {a}\n  - {b}\n    - {c}\n- {d}\n\nNote.\n", b, None, f"- {a}\n- {d}\n\nNote.\n- {b}\n  - {c}\n"),
                # A parent without a row counts as none.
                (f"- {a}\n  - {b}\n- {c}\n", b, d, f"- {a}\n- {c}\n- {b}\n"),
                (f"- {a}\n- Later\n  - {b}\n- {c}\n", b, d, f"- {a}\n- Later\n  - {b}\n- {c}\n"),
                (f"- {a}\n- {b}\n", d, a, f"- {a}\n- {b}\n"),
                # A row already nested under its parent keeps its place and spelling.
                (f"- {a}\n  - Later\n\t  * {b}\n  - {c}\n", b, a, f"- {a}\n  - Later\n\t  * {b}\n  - {c}\n"),
                # The parent leaves the row it was nested in.
                (f"- {a}\n  - {b}\n    - {c}\n- {d}\n", a, b, f"- {d}\n- {b}\n  - {c}\n  - {a}\n"),
                (f"1. {a}\n2. {b}\n   - {c}\n", b, a, f"1. {a}\n   - {b}\n     - {c}\n"),
                (f"-\t{a}\n\t-\t{b}\n\t\t-\t{c}\n* {d}\n", b, d, f"-\t{a}\n* {d}\n  - {b}\n    -   {c}\n"),
                # The last line of the file has no ending.
                (f"- {a}\n- {b}", a, b, f"- {b}\n  - {a}\n"),
            ):
                with self.subTest(text=text, child=child, parent=parent):
                    section = create_sections(DocumentText.from_text(f"# Epics\n{text}"), {"*": "*"}, 1)["*"]
                    tree = EpicTreeSection(section, storage)
                    parent_id = EpicId(parent) if parent else None
                    nested = {link.label: link.parent for link in tree.parsed_links}
                    tree.place(EpicId(child), parent_id)
                    self.assertEqual(section.text.get_text(), expected)
                    if EpicId(child) in nested:
                        nested[EpicId(child)] = parent_id if parent_id in nested else None
                    # Only a parent taken out of the moved row loses its own parent.
                    if nested.get(parent_id) == EpicId(child):
                        nested[parent_id] = None
                    self.assertEqual({link.label: link.parent for link in tree.parsed_links}, nested)
                    tree.place(EpicId(child), parent_id)
                    self.assertEqual(section.text.get_text(), expected)

    def test_project_write_completes_epic_rows_and_keeps_the_other_lines(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            (root / "all_epics").mkdir()
            for number, title in enumerate(("One", "Two", "Three", "Four"), start=1):
                (root / f"all_epics/EPIC-FOO-000{number}.md").write_text(f"# {title}\n", encoding="utf-8")
            path = root / "projects/FOO/readme.md"
            path.parent.mkdir(parents=True)
            head = ("# FOO\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | PROJECT-FOO |\n| FIELD_SHORTNAME | FOO |\n"
                    "| FIELD_ASSIGNEE | |\n\n## Description\n## Epics\n")
            link = "[EPIC-FOO-000{0}](../../all_epics/EPIC-FOO-000{0}.md)".format
            draft = (f"\nNotes on EPIC-FOO-0001 stay.\n\n* EPIC-FOO-0001\n  continued\n\n  + {link(2)}\n"
                     f"- Later\n  - {link(3)} Old title\n1. [EPIC-FOO-0004](stale.md)\n\n## Tasks\n- TASK-FOO-0001 as written\n")
            complete = (f"\nNotes on EPIC-FOO-0001 stay.\n\n* {link(1)} One\n  continued\n\n  + {link(2)} Two\n"
                        f"- Later\n  - {link(3)} Three\n1. {link(4)} Four\n\n## Tasks\n- TASK-FOO-0001 as written\n")
            expected = (head + complete).replace("\n", "\r\n").encode()
            for text in (draft, complete):
                path.write_bytes((head + text).replace("\n", "\r\n").encode())
                ProjectEntity(ProjectId("PROJECT-FOO"), ObjectStorage(root)).write()
                self.assertEqual(path.read_bytes(), expected)

            # A missing epic card stops the write before the file changes.
            (root / "all_epics/EPIC-FOO-0003.md").unlink()
            with self.assertRaisesRegex(ParseError, "an existing card all_epics/EPIC-FOO-0003.md"):
                ProjectEntity(ProjectId("PROJECT-FOO"), ObjectStorage(root)).write()
            self.assertEqual(path.read_bytes(), expected)

    def test_sprint_list_section_parses_and_rebuilds_in_order(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            storage = ObjectStorage(root)
            text = DocumentText.from_text(
                "# Active\n\nSPRINT-FOO-0001\n\n- [SPRINT-FOO-0002](stale.md)\n",
                str(root / "projects/FOO/sprints"), "active.md",
            )
            section = create_sections(text, {"*": "*"}, 1)["*"]
            entries = LinkListSection(section, storage, SprintLink)
            first, second = entries.parsed_links
            self.assertEqual([first.label.id, second.label.id], ["SPRINT-FOO-0001", "SPRINT-FOO-0002"])

            sprints = root / "all_sprints"
            sprints.mkdir()
            (sprints / "SPRINT-FOO-0001.md").write_text("# First\n", encoding="utf-8")
            (sprints / "SPRINT-FOO-0002.md").write_text("# Second\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n", encoding="utf-8")
            entries.clear()
            entries.append(second)
            entries.append(first)
            self.assertEqual(entries.parsed_links, [first, second])
            self.assertEqual(
                section.text.get_text(),
                "- [SPRINT-FOO-0002](../../../all_sprints/SPRINT-FOO-0002.md) Second [RUNNING]\n"
                "- [SPRINT-FOO-0001](../../../all_sprints/SPRINT-FOO-0001.md) First [OPEN]\n",
            )
            self.assertEqual(LinkListSection(section, storage, SprintLink).parsed_links, [second, first])

    def test_sprint_list_section_reports_invalid_row_at_its_source_line(self):
        for row in ("unlinked sprint", "- [OTHER](../../../all_sprints/SPRINT-FOO-0000.md)"):
            with self.subTest(row=row):
                text = self._document_text(f"# Backlog\n\n{row}\n")
                section = create_sections(text, {"*": "*"}, 1)["*"]
                with self.assertRaisesRegex(ParseError, r"line\(s\): 3 - 3"):
                    LinkListSection(section, self.storage, SprintLink)

    def test_object_storage_loads_and_caches_each_entity_type(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            storage = ObjectStorage(root)
            for filename, expected_type, fields in (
                (
                    "all_tasks/TASK-FOO-0001.md",
                    TaskEntity,
                    {"ID": "TASK-FOO-0001", "STATUS": "DONE", "ASSIGNEE": "Ana_Silva"},
                ),
                ("all_epics/EPIC-FOO-0001.md", EpicEntity, {"ID": "EPIC-FOO-0001", "ASSIGNEE": "Ana_Silva"}),
                ("all_users/Ana_Silva.md", UserEntity, {}),
                ("projects/FOO/readme.md", ProjectEntity, {"ID": "PROJECT-FOO", "SHORTNAME": "FOO"}),
                (
                    "all_sprints/SPRINT-FOO-0001.md",
                    SprintEntity,
                    {
                        "ID": "SPRINT-FOO-0001",
                        "STATE": "RUNNING",
                        "START_TIME": "2026-11-23T09:00:00Z",
                        "END_TIME": "",
                        "CLOSED_AT": "",
                        "DURATION": "P7D",
                    },
                ),
            ):
                with self.subTest(filename=filename):
                    path = root / filename
                    path.parent.mkdir(parents=True, exist_ok=True)
                    rows = "".join(f"| FIELD_{name} | {value} |\n" for name, value in fields.items())
                    path.write_text("# Example\n\n## Fields\n\n| Name | Value |\n| --- | --- |\n" + rows, encoding="utf-8")

                    identifier = create_id_from_path(Path(filename))
                    entity = storage.get_object(identifier)
                    self.assertIs(type(entity), expected_type)
                    self.assertIs(entity.store, storage)
                    self.assertEqual(entity.document.filename, path.name)

                    another_id = create_id_from_path(Path(filename))
                    self.assertIs(storage.get_object(another_id), entity)
                    self.assertIsNot(ObjectStorage(root).get_object(identifier), entity)

            for name, expected_type in (("active", ActiveSprintListEntity), ("backlog", BacklogSprintListEntity),
                                        ("completed", CompletedSprintListEntity)):
                with self.subTest(name=name):
                    path = root / f"projects/FOO/sprints/{name}.md"
                    path.parent.mkdir(exist_ok=True)
                    path.write_text("# Sprints\n", encoding="utf-8")
                    identifier = create_id_from_path(path.relative_to(root))
                    self.assertIs(type(storage.get_object(identifier)), expected_type)

            with self.assertRaisesRegex(TypeError, "Unsupported entity ID type FileId"):
                storage.get_object(FileId.from_path(Path("all_tasks/draft.md")))

    def test_resolve_file_path_uses_the_store_root_and_preserves_the_id(self):
        identifier = TaskId("FOO-0001")
        relative_file = Path("all_tasks/TASK-FOO-0001.md")
        for checkout in ("working", "historical"):
            root = Path.cwd() / checkout
            storage = ObjectStorage(tracking_root=root)
            self.assertEqual(storage.resolve_file_path(identifier), root / relative_file)
            self.assertEqual(identifier.path, relative_file.parent)

    def test_object_storage_rejects_absolute_and_escaping_paths_even_on_cache_hits(self):
        with TrackerDirectory("tracker") as directory:
            root = Path(directory) / "tracker"
            valid = TaskId("FOO-0001")
            file = root / valid.path / valid.filename
            file.parent.mkdir(parents=True)
            file.write_text("# Task\n", encoding="utf-8")
            storage = ObjectStorage(root)
            for cached in (False, True):
                if cached:
                    storage.get_object(valid)
                for bad_path in (file.parent, Path("../outside")):
                    with self.subTest(cached=cached, path=bad_path):
                        invalid = TaskId(valid.id)
                        invalid.path = bad_path
                        with self.assertRaises(ValueError):
                            storage.get_object(invalid)

    def test_redirected_card_cannot_be_loaded_from_cache_or_written(self):
        with TrackerDirectory("tracker") as directory:
            storage = ObjectStorage(Path(directory) / "tracker")
            identifier = TaskId("FOO-0001")
            file = storage.resolve_file_path(identifier)
            file.parent.mkdir(parents=True)
            file.write_text("# Task\n", encoding="utf-8")
            task = storage.get_object(identifier)
            outside = Path(directory) / "outside.md"
            file.rename(outside)
            try:
                file.symlink_to(outside)
            except OSError as error:
                self.skipTest(f"Cannot create symlinks on this system: {error}")
            with self.assertRaises(ValueError):
                storage.get_object(identifier)
            with self.assertRaises(ValueError):
                task.write()
            self.assertEqual(outside.read_text(encoding="utf-8"), "# Task\n")

    def test_rooted_stores_load_the_same_relative_id_from_their_own_roots(self):
        relative_path = Path("all_users/Ana_Silva.md")
        identifier = create_id_from_path(relative_path)
        with TrackerDirectory() as directory:
            for title in ("Old name", "Working name"):
                root = Path(directory) / title
                path = root / relative_path
                path.parent.mkdir(parents=True)
                path.write_text(f"# {title}\n## Fields\n## Epics\n## Tasks\n", encoding="utf-8")

                storage = ObjectStorage(tracking_root=root)
                entity = storage.get_object(identifier)
                self.assertEqual(entity.document.body["*"].header, title)
                self.assertEqual(entity.id.path / entity.id.filename, relative_path)
                self.assertEqual(entity.document.file_path, path)
                self.assertEqual(identifier.path, relative_path.parent)
                self.assertIs(storage.get_object(identifier), entity)

    def test_task_reconstructs_an_absent_or_empty_status(self):
        with TrackerDirectory() as directory:
            task_id = TaskId("FOO-0001")
            storage = ObjectStorage(Path(directory))
            path = storage.resolve_file_path(task_id)
            path.parent.mkdir()
            for row, expected in (("", "TODO"), ("| FIELD_STATUS | |\n", "TODO"), ("| FIELD_STATUS | DONE |\n", "DONE")):
                with self.subTest(row=row):
                    path.write_text("# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n" + row, encoding="utf-8")
                    task = TaskEntity(task_id, storage)
                    self.assertEqual(task.field_status.status.normalized, expected)
                    task.write()
                    self.assertIn(f"| FIELD_STATUS | {expected} |", path.read_text(encoding="utf-8").splitlines())
            path.write_text("# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | STARTED |\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                TaskEntity(task_id, storage)

    def test_sprint_reads_and_writes_task_status_lists(self):
        with TrackerDirectory() as directory:
            root = Path(directory)
            storage = ObjectStorage(root)
            sprint_id = SprintId("FOO-0001")
            path = storage.resolve_file_path(sprint_id)
            path.parent.mkdir()
            source = (
                "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n| FIELD_DURATION | P7D |\n\n"
                "## Tasks\n### DONE\n- TASK-FOO-0003 Assignee:[]\n"
                "### TODO\n- [TASK-FOO-0001](stale.md) Stale title Assignee: Ana   Silva\n"
                "### IN_PROGRESS\n- TASK-FOO-0002 Assignee:[]\n"
            )
            path.write_text(source, encoding="utf-8")
            sprint = SprintEntity(sprint_id, storage)
            todo, = sprint.groups["TODO"]
            in_progress, = sprint.groups["IN_PROGRESS"]
            done, = sprint.groups["DONE"]
            self.assertIsInstance(todo, InSprintTaskLink)
            self.assertEqual(todo.field_assignee.field_value.normalized, "Ana_Silva")
            self.assertEqual([link.label.id for link in (todo, in_progress, done)], [
                "TASK-FOO-0001", "TASK-FOO-0002", "TASK-FOO-0003",
            ])
            with self.assertRaisesRegex(ParseError, "an existing card"):
                sprint.write()
            self.assertEqual(path.read_text(encoding="utf-8"), source)

            task_dir = root / "all_tasks"
            task_dir.mkdir()
            for number, title in enumerate(("First task", "Second task", "Third task"), 1):
                (task_dir / f"TASK-FOO-{number:04}.md").write_text(f"# {title}\n", encoding="utf-8")
            sprint.groups["TODO"].append(sprint.groups["IN_PROGRESS"].pop())
            # A backlog sprint keeps its written group order.
            expected = (
                "## Tasks\n### DONE\n"
                "- [TASK-FOO-0003](../all_tasks/TASK-FOO-0003.md) Third task Assignee:[]\n"
                "### TODO\n"
                "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) First task Assignee:[Ana_Silva]\n"
                "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Second task Assignee:[]\n"
                "### IN_PROGRESS\n"
            )
            for _ in range(2):
                sprint.write()
                self.assertEqual(path.read_text(encoding="utf-8").count(expected), 1)

    def test_sprint_reconstructs_an_absent_or_empty_state(self):
        with TrackerDirectory() as directory:
            sprint_id = SprintId("FOO-0001")
            storage = ObjectStorage(Path(directory))
            path = storage.resolve_file_path(sprint_id)
            path.parent.mkdir()
            card = (
                "# Iteration\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n| FIELD_DURATION | P7D |\n"
                "| FIELD_END_TIME | |\n| FIELD_CLOSED_AT | |\n"
            )
            for state in (None, "", "OPEN", "RUNNING", "CLOSED"):
                with self.subTest(state=state):
                    row = "" if state is None else f"| FIELD_STATE | {state} |\n"
                    path.write_text(card + row, encoding="utf-8")
                    sprint = SprintEntity(sprint_id, storage)
                    expected = state or "OPEN"
                    self.assertEqual(sprint.field_state.state.normalized, expected)
                    sprint.write()
                    self.assertIn(f"| FIELD_STATE | {expected} |", path.read_text(encoding="utf-8").splitlines())
            for invalid in ("TODO",):
                with self.subTest(state=invalid):
                    path.write_text(card + f"| FIELD_STATE | {invalid} |\n", encoding="utf-8")
                    with self.assertRaises(ValueError):
                        SprintEntity(sprint_id, storage)

    def test_sprint_instantiates_missing_schedule_fields(self):
        with TrackerDirectory() as directory:
            sprint_id = SprintId("FOO-0001")
            storage = ObjectStorage(Path(directory))
            path = storage.resolve_file_path(sprint_id)
            path.parent.mkdir()
            card = "# Iteration\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | CLOSED |\n"
            for end_time in ("", "2026-11-23T09:00:00Z"):
                with self.subTest(end_time=end_time):
                    source = card
                    if end_time:
                        source += f"| FIELD_END_TIME | {end_time} |\n"
                    path.write_text(source, encoding="utf-8")
                    sprint = SprintEntity(sprint_id, storage)
                    self.assertIsNone(sprint.field_start_time.start_time)
                    self.assertEqual(sprint.field_end_time.end_time, end_time or None)
                    self.assertIsNone(sprint.field_closed_at.closed_at)
                    self.assertIsNone(sprint.field_duration.duration)
                    self.assertEqual(path.read_text(encoding="utf-8"), source)
                    if end_time:
                        with self.assertRaisesRegex(ParseError, "at least two"):
                            sprint.write()
                        self.assertEqual(path.read_text(encoding="utf-8"), source)
                    else:
                        sprint.write()
                        for name in ("START_TIME", "END_TIME", "DURATION"):
                            self.assertIn(f"| FIELD_{name} | |", path.read_text(encoding="utf-8"))

            path.write_text(card.replace("CLOSED", "RUNNING"), encoding="utf-8")
            with self.assertRaisesRegex(ParseError, "at least two"):
                SprintEntity(sprint_id, storage).write()

    def test_sprint_write_reconciles_schedule(self):
        start = "2028-02-28T23:00:00.123456789Z"
        end = "2028-03-01T00:02:03.123456789Z"
        duration = "P1DT1H2M3S"
        with TrackerDirectory() as directory:
            sprint_id = SprintId("FOO-0001")
            storage = ObjectStorage(Path(directory))
            path = storage.resolve_file_path(sprint_id)
            path.parent.mkdir()
            for values, expected in (
                ((start, "", duration), (start, end, duration)),
                ((None, end, duration), (start, end, duration)),
                ((start, end, None), (start, end, duration)),
                ((start, end, "PT90123S"), (start, end, "PT90123S")),
                (("2016-12-31T23:59:59Z", None, "PT1S"), ("2016-12-31T23:59:59Z", "2016-12-31T23:59:60Z", "PT1S")),
                ((start, end, "P2D"), None),
                ((end, start, None), None),
                ((start, end.replace("789Z", "788Z"), None), None),
                ((None, None, duration), None),
                (("9999-12-31T23:59:59Z", None, "PT1S"), None),
            ):
                with self.subTest(values=values):
                    names = ("FIELD_START_TIME", "FIELD_END_TIME", "FIELD_DURATION")
                    source = "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n" + "".join(
                        f"| {name} | {value} |\n" for name, value in zip(names, values) if value is not None
                    )
                    path.write_text(source, encoding="utf-8")
                    sprint = SprintEntity(sprint_id, storage)
                    if expected is None:
                        with self.assertRaises(ParseError) as error:
                            sprint.write()
                        self.assertIn(str(path), str(error.exception))
                        self.assertEqual(path.read_text(encoding="utf-8"), source)
                    else:
                        sprint.write()
                        saved = SprintEntity(sprint_id, storage)
                        self.assertEqual(
                            (saved.field_start_time.start_time, saved.field_end_time.end_time,
                             saved.field_duration.duration), expected,
                        )

    def test_object_storage_reads_an_empty_assignee_as_unassigned(self):
        with TrackerDirectory() as directory:
            identifier = TaskId("FOO-0001")
            storage = ObjectStorage(Path(directory))
            path = storage.resolve_file_path(identifier)
            path.parent.mkdir()
            path.write_text(
                "# Task\n\n## Fields\n\n| Name | Value |\n| --- | --- |\n"
                "| FIELD_ID | TASK-FOO-0001 |\n"
                "| FIELD_STATUS | DONE |\n"
                "| FIELD_ASSIGNEE | |\n",
                encoding="utf-8",
            )
            self.assertIsNone(storage.get_object(identifier).field_assignee.assignee)

    def test_object_storage_retries_after_a_missing_file(self):
        with TrackerDirectory() as directory:
            identifier = UserId("Ana_Silva")
            storage = ObjectStorage(Path(directory))
            with self.assertRaises(FileNotFoundError):
                storage.get_object(identifier)

            path = storage.resolve_file_path(identifier)
            path.parent.mkdir()
            path.write_text("# Ana Silva\n", encoding="utf-8")
            self.assertIsInstance(storage.get_object(identifier), UserEntity)

    def test_entity_id_path_factories_reject_wrong_layout_or_filename(self):
        for factory, filename in (
            (TaskId.from_path, "all_epics/TASK-FOO-0001.md"),
            (create_id_from_path, "all_tasks/EPIC-FOO-0001.md"),
            (create_id_from_path, "all_tasks/FOO-0001.md"),
            (create_id_from_path, "all_tasks/task-foo-0001.md"),
            (create_id_from_path, "all_tasks/00010000/TASK-FOO-10000.md"),
            (create_id_from_path, "all_users/Ana_Silva.txt"),
            (create_id_from_path, "all_sprints/checkout pilot.md"),
            (create_id_from_path, "all_sprints/checkout-pilot.md"),
            (create_id_from_path, "projects/foo/readme.md"),
            (create_id_from_path, "projects/FOO/sprints/Active.md"),
            (create_id_from_path, "archive/all_tasks/TASK-FOO-0001.md"),
        ):
            with self.subTest(filename=filename):
                with self.assertRaises(ValueError):
                    factory(Path(filename))

    def test_entity_ids_use_normalized_text_as_dictionary_keys(self):
        identifier = TaskId(" ttrack 0008 ")
        equivalent = TaskId("TASK-TTRACK-0008")
        keyed_by_id = {identifier: "task"}

        self.assertEqual(hash(identifier), hash(equivalent))
        self.assertEqual(keyed_by_id[equivalent], "task")
        self.assertNotIn(SprintId("TTRACK-0008"), keyed_by_id)

    def test_account_id_keeps_its_document_text(self):
        account = AccountId(self._document_text("provider:Ana"))
        self.assertIsInstance(account, AccountId)
        self.assertEqual(account.original.get_text(), "provider:Ana")
        self.assertEqual(account.normalized, "provider:Ana")

    def test_generic_field_preserves_the_unconverted_value(self):
        text = "|FIELD_STATUS |  today: {draft} |\r\n"
        source = self._document_text("# Task\r\n" + text)
        field = Field(source.slice(1, 2))

        self.assertIsInstance(field.field_name, FieldName)
        self.assertEqual(field.field_name, "FIELD_STATUS")
        self.assertEqual(field.field_value, "today: {draft}")
        self.assertIsInstance(field.original, DocumentText)
        self.assertEqual(field.original.get_text(), text)
        self.assertEqual(list(field.field_name.original), [(2, "FIELD_STATUS")])
        self.assertEqual(list(field.field_value.original), [(2, "today: {draft}")])
        self.assertEqual(field.normalized, "| FIELD_STATUS | today: {draft} |")
        self.assertEqual(Field(self._document_text("| FIELD_STATUS | |")).field_value, "")

    def test_field_constructors_reuse_a_parsed_field(self):
        source = self._document_text("# Task\n| field_status | REVIEW |\n")
        field = Field(source.slice(1, 2))
        copy = Field(field)
        self.assertIs(copy.original, field.original)
        self.assertIs(copy.normalized, field.normalized)
        self.assertIs(copy.field_name, field.field_name)
        self.assertIs(copy.field_value, field.field_value)

        typed = TaskStatusField(field, workflow=REVIEW_ONLY)
        self.assertEqual(typed.status, "REVIEW")
        self.assertIs(typed.original, field.original)
        self.assertIs(typed.status.original, field.field_value.original)
        self.assertIs(typed.field_value, field.field_value)

        with self.assertRaises(ParseError) as caught:
            TaskIdField(field)
        message = str(caught.exception)
        self.assertIn(f"file: {Path(source.path) / source.filename}", message)
        self.assertIn("line(s): 2 - 2", message)
        self.assertIn("mismatches the pattern: FIELD_ID", message)

    def test_field_section_reads_a_table_with_any_padding(self):
        header = "|Name  | value|\r\n| :--- | ---: |\r\n"
        first = "|FIELD_ID|TASK-TTRACK-0008|\r\n"
        second = "| FIELD_STATUS    |   TODO   |\r\n"
        source = self._document_text("\r\n" + header + first + "\r\n" + second + "\r\n")

        section = FieldSection(Section("Fields", source, source, {}, 2, []))
        self.assertEqual([field.original.get_text() for field in section.parsed_fields], [first, second])
        self.assertEqual([next(iter(field.original))[0] for field in section.parsed_fields], [4, 6])
        section.set_fields(section.parsed_fields[1:])
        self.assertEqual(section.section.text.get_text(), "\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n"
                                                         "| FIELD_ID | TASK-TTRACK-0008 |\n\n")
        for text, line, message in (
            (header + first + "\r\nA description belongs in its own section.\r\n", 5, "| FIELD_NAME | value |"),
            (first, 1, "Start the table under ## Fields with the line | Name | Value |"),
            ("{FIELD_ID}:{TASK-TTRACK-0008}\n", 1, "Start the table under ## Fields with the line | Name | Value |"),
            ("| Name | Value |\n" + first, 2, "Start the table under ## Fields with the line | --- | --- |"),
        ):
            with self.subTest(text=text):
                malformed = self._document_text(text)
                with self.assertRaises(ParseError) as caught:
                    FieldSection(Section("Fields", malformed, malformed, {}, 2, []))
                self.assertIn(f"line(s): {line} - {line}\n", str(caught.exception))
                self.assertIn(message, str(caught.exception))

    def test_field_name_trims_its_cell_and_validates_normalized_form(self):
        original = " \tfIeLd_start_time2 "
        text = self._document_text(f"|{original}| value |\r\n")
        field_name = FieldName(input_str=text)
        self.assertIsInstance(field_name, EntityText)
        self.assertEqual(field_name.original.get_text(), original.strip())
        self.assertEqual(field_name.normalized, "FIELD_START_TIME2")
        for name in ("Status", "FIELD_2", "FIELD_A-B", "FIELD_\nA", "FIELD_A B", " \t"):
            with self.subTest(name=name), self.assertRaises(ParseError):
                FieldName(self._document_text(f"|{name}| value |"))

    def test_field_value_trims_its_cell_and_reads_escaped_pipes(self):
        for text, value in (("", ""), (" \tTODO: {draft} ", "TODO: {draft}"), (r" a\|b ", "a|b"), (r" a\b\ ", "a\\b\\")):
            with self.subTest(text=text):
                source = self._document_text(f"| FIELD_STATUS |{text}|\r\n")
                field_value = FieldValue(input_str=source)
                self.assertEqual(field_value.original.get_text(), value)
                self.assertEqual(field_value.normalized, value)
        for text in ("one\ntwo", "one\rtwo", "one\r\ntwo"):
            with self.subTest(text=text), self.assertRaises(ParseError):
                FieldValue(self._document_text(f"| FIELD_STATUS | {text} |"))

    def test_generic_field_round_trips_pipes_and_backslashes(self):
        for value in ("", "today: {draft}", "a|b", "||", "a\\", r"a\|b", r"\\|"):
            with self.subTest(value=value):
                field = Field(self._document_text(field_row("field_custom", value)))
                self.assertEqual((field.field_name, field.field_value), ("FIELD_CUSTOM", value))
                self.assertEqual(Field(self._document_text(field.normalized)).field_value, value)

    def test_generic_field_rejects_a_malformed_or_multiline_row(self):
        for text in ("TODO", "{FIELD_STATUS}:{TODO}", "| FIELD_STATUS |", "| FIELD_STATUS | a | b |", r"| FIELD_STATUS | a\|",
                     "| FIELD_STATUS | TO\nDO |"):
            with self.subTest(text=text), self.assertRaises(ParseError):
                Field(self._document_text(text))

    def test_field_parse_error_reports_the_row_on_its_source_line(self):
        source = self._document_text("# Task\r\n| FIELD_STATUS | TODO\r\n")

        with self.assertRaises(ParseError) as caught:
            Field(source.slice(1, 2))
        self.assertEqual(
            str(caught.exception),
            f"\nfile: {Path(source.path) / source.filename}\n"
            "line(s): 2 - 2\n"
            "| FIELD_STATUS | TODO\r\n"
            "mismatches the pattern: | FIELD_NAME | value |",
        )
        self.assertEqual(caught.exception.stack.split(" -> ")[-3:], ["Field.__init__", "FieldName.__init__", "_field_cell"])

    def test_field_rejects_multiple_source_lines_with_the_field_row_pattern(self):
        source = self._document_text("# Task\n| FIELD_STATUS | TODO |\n| FIELD_STATUS | DONE |\n")
        with self.assertRaises(ParseError) as caught:
            Field(source.slice(1, -1))

        self.assertIn("line(s): 2 - 3", str(caught.exception))
        self.assertIn("mismatches the pattern: | FIELD_NAME | value |", str(caught.exception))

    def test_timestamp_preserves_input_and_matches_entire_value(self):
        text = "2026-11-25T09:00:00.123456789Z"
        timestamp = DateTime(self._document_text(text))

        self.assertNotIsInstance(timestamp, str)
        self.assertEqual(timestamp.original.get_text(), text)
        self.assertEqual(timestamp.normalized, text)
        self.assertEqual(str(timestamp), text)
        self.assertEqual(hash(timestamp), hash(text))
        with self.assertRaises(ValueError):
            DateTime(self._document_text(text + "\n"))

    def test_enum_accepts_values_from_the_supplied_definition(self):
        field = TaskStatusField(self._document_text("| FIELD_STATUS | REVIEW |"), workflow=REVIEW_ONLY)
        self.assertIsInstance(field.status, TaskStatus)
        self.assertEqual(field.status, "REVIEW")
        with self.assertRaises(ValueError):
            TaskStatusField(self._document_text("| FIELD_STATUS | DONE |"), workflow=REVIEW_ONLY)

    def test_custom_fields_keep_unmodeled_rows_and_check_them_against_the_schema(self):
        text = DocumentText("tracker", "TASK-FOO-0001.md", [
            (1, "| Name | Value |\n"), (2, "| --- | --- |\n"),
            (3, "| FIELD_ID | TASK-FOO-0001 |\n"), (4, "| FIELD_DUE | tomorrow |\n"), (5, "| FIELD_LEVEL | LOW |\n"),
            (6, "| FIELD_NOTE | |\n"),
        ], {4, 5})
        section = FieldSection(Section("Fields", text, text, {}, 2, []))
        schema = {
            "FIELD_DUE": FieldDefinition("date", False),
            "FIELD_LEVEL": FieldDefinition("enum", False, None, ("LOW", "HIGH"), {"LOW": ("HIGH",), "HIGH": ()}),
            "FIELD_SIZE": FieldDefinition("integer", True, 3),
            "FIELD_DONE": FieldDefinition("boolean", False, False),
            "FIELD_NOTE": FieldDefinition("string", False),
        }
        custom = CustomFields(section.parsed_fields, {"FIELD_ID"}, schema, datetime(2026, 11, 19, 9, tzinfo=timezone.utc))
        self.assertEqual([row.normalized for row in custom.rows()],
                         ["| FIELD_DUE | 2026-11-20 |", "| FIELD_LEVEL | LOW |", "| FIELD_NOTE | |"])
        self.assertEqual(list(custom.rows()[0].original), [(4, "| FIELD_DUE | 2026-11-20 |")])
        with self.assertRaisesRegex(ParseError, "a value for the required field FIELD_SIZE"):
            custom.check_required(text)
        custom.apply_defaults()
        self.assertEqual([row.normalized for row in custom.rows()][-2:], ["| FIELD_SIZE | 3 |", "| FIELD_DONE | false |"])
        custom.check_required(text)

        low, high = section.parsed_fields[2], Field(self._document_text("| FIELD_LEVEL | HIGH |"))
        custom.on_field_changed(low, high, True)
        with self.assertRaisesRegex(ParseError, "not 'HIGH' to 'LOW'"):
            custom.on_field_changed(high, low, True)
        custom.on_field_changed(high, low, False)
        custom.on_field_changed(None, Field(self._document_text("| FIELD_OTHER | anything |")), False)

        # The constructor reports an undeclared field and a value of another type at the row.
        reference_time = datetime(2026, 11, 19, 9, tzinfo=timezone.utc)
        for row, message in (("| FIELD_LEVEL | MID |", "'MID' is not one of the declared values"),
                             ("| FIELD_SIZE | 3.5 |", "'3.5' is not a integer value"),
                             ("| FIELD_DONE | yes |", "'yes' is not a boolean value"),
                             ("| FIELD_OTHER | anything |", "a field the CONFIG schema declares, not FIELD_OTHER")):
            with self.subTest(row=row), self.assertRaisesRegex(ParseError, re.escape(message)):
                CustomFields([Field(self._document_text(row))], set(), schema, reference_time)

    def test_blank_schedule_row_keeps_its_name(self):
        field = SprintEndTimeField(self._document_text("| FIELD_END_TIME | |"))

        self.assertEqual(field.field_name, "FIELD_END_TIME")
        self.assertEqual(field.field_value.normalized, "")
        self.assertIsNone(field.end_time)
