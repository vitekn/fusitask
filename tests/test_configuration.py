import json
from pathlib import Path
import re
import shutil
from git_directory import GitDirectory
import unittest

from fusitask.configuration import Grant, load_configuration, load_sprint_order
from fusitask.model.field_definition import FieldDefinition
from fusitask.model.errors import ParseError
from fusitask.model.object_storage import ObjectStorage

_REPO = Path(__file__).resolve().parents[1]
_STARTER_CONFIG = _REPO / "product/git-store/starter/CONFIG"
_SETTINGS = {
    "formatVersion": 1, "defaultBranch": "master", "configVersion": 1, "migrations": [],
    "taskWorkflow": {"values": ["TODO", "IN_PROGRESS", "DONE"], "default": "TODO"},
}


def location(error):
    """Return the file and first line that a ParseError message names."""
    match = re.search(r"^file: (.*)\nline\(s\): (\d+)", str(error), re.MULTILINE)
    return Path(match[1]), int(match[2])


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        temporary = GitDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "task-tracking"
        self.config = self.root / "CONFIG"
        shutil.copytree(_STARTER_CONFIG, self.config)

    def write_config(self, file, heading, data):
        path = self.config / file
        payload = json.dumps(data, indent=2)
        path.write_text(f"# Example\n\n## {heading}\n\n```json\n{payload}\n```\n", encoding="utf-8")
        return path

    def task_schema(self, **fields):
        return self.write_config("task-fields.md", "Schema", {"version": 1, "fields": fields})

    def assert_refused(self, path, line, message=""):
        """Assert that loading raises a ParseError at `path` and `line` whose message contains `message`."""
        with self.assertRaises(ParseError) as caught:
            load_configuration(self.root)
        self.assertEqual(location(caught.exception), (path, line))
        self.assertIn(message, str(caught.exception))

    def test_loads_the_starter_and_live_configuration(self):
        for root in (self.root, _REPO / "task-tracking"):
            with self.subTest(root=root):
                configuration = load_configuration(root)
                self.assertEqual(configuration.settings.default_branch, "master")
                self.assertEqual(configuration.settings.format_version, 1)
                self.assertEqual(set(configuration.schemas), {"task", "epic", "project"})
                status = configuration.task_workflow
                self.assertEqual((status.default, status.values), ("TODO", ("TODO", "IN_PROGRESS", "DONE")))
                self.assertIsNone(status.transitions)
                self.assertEqual(configuration.grants, ())

    def test_loads_typed_defaults_ordered_enums_transitions_and_grants(self):
        self.write_config("repository.md", "Settings", {
            "formatVersion": 1,
            "defaultBranch": "master",
            "configVersion": 1,
            "migrations": [],
            "taskWorkflow": {
                "default": "OPEN",
                "values": ["DONE", "OPEN"],
                "transitions": {"LEGACY": ["OPEN"], "OPEN": ["DONE"], "DONE": []},
            },
        })
        self.task_schema(
            FIELD_COUNT={"type": "integer", "required": False, "default": 0},
            FIELD_FLAG={"type": "boolean", "required": False, "default": False},
            FIELD_DUE={"type": "datetime", "required": False, "default": "2026-11-19T09:00:00.1Z"},
        )
        self.write_config("permissions.md", "Grants", {"version": 1, "grants": [
            {"subject": "vitek", "scope": "project:FOO", "actions": ["task.edit", "comment.edit-own"]},
            {"subject": "maintainer", "scope": "repository", "actions": ["config.edit"]},
        ]})
        configuration = load_configuration(self.root)
        schema = configuration.schemas["task"]
        self.assertEqual(configuration.task_workflow.values, ("DONE", "OPEN"))
        self.assertEqual(configuration.task_workflow.default, "OPEN")
        self.assertTrue(configuration.task_workflow.required)
        self.assertEqual(configuration.task_workflow, configuration.settings.task_workflow)
        self.assertEqual(configuration.task_workflow.transitions, {"LEGACY": ("OPEN",), "OPEN": ("DONE",), "DONE": ()})
        self.assertIs(type(schema["FIELD_COUNT"].default), int)
        self.assertIs(schema["FIELD_FLAG"].default, False)
        self.assertEqual(configuration.grants, (
            Grant("vitek", "project:FOO", ("task.edit", "comment.edit-own")),
            Grant("maintainer", "repository", ("config.edit",)),
        ))

    def test_requires_task_workflow_and_reserves_the_status_field(self):
        path = self.write_config("repository.md", "Settings",
                                 {key: value for key, value in _SETTINGS.items() if key != "taskWorkflow"})
        self.assert_refused(path, 5, "Settings needs keys: taskWorkflow")
        self.write_config("repository.md", "Settings", _SETTINGS)
        path = self.task_schema(FIELD_STATUS={"type": "enum", "required": True, "values": ["WAITING", "READY"]})
        self.assert_refused(path, 5, "FIELD_STATUS is reserved")

    def test_task_workflow_overrides_options_but_cannot_redefine_the_field(self):
        for workflow in (
            {"values": ["READY"], "required": False},
            {"values": ["READY"], "type": "string"},
            {"values": ["READY"], "default": "TODO"},
            {"values": ["READY", "READY"]},
        ):
            with self.subTest(workflow=workflow):
                path = self.write_config("repository.md", "Settings", {
                    **_SETTINGS, "taskWorkflow": workflow,
                })
                self.assert_refused(path, 5)

    def test_finds_only_top_level_json_in_the_designated_section(self):
        settings = self.config / "repository.md"
        settings.write_text("""# Settings

> ## Settings
>
> ```json
> {"formatVersion": 2, "defaultBranch": "wrong"}
> ```

## Settings

This section has no top-level JSON.

## Examples

```json
{"formatVersion": 1, "defaultBranch": "wrong"}
```
""", encoding="utf-8")
        self.assert_refused(settings, 9, "Add one json code block under '## Settings'")

    def test_ignores_json_in_other_fences_and_headings_inside_fences(self):
        settings = self.config / "repository.md"
        settings.write_text("""# Settings

## Settings

````markdown
## Settings
```json
{"formatVersion": 2, "defaultBranch": "wrong"}
```
````

### Example

```json
{"formatVersion": 1, "defaultBranch": "release", "taskWorkflow": {"values": ["TODO"]}, "configVersion": 1, "migrations": []}
```
""", encoding="utf-8")
        self.assertEqual(load_configuration(self.root).settings.default_branch, "release")

    def test_reports_missing_and_repeated_sections_and_blocks(self):
        settings = self.config / "repository.md"
        block = '```json\n{"formatVersion": 1, "defaultBranch": "master"}\n```\n'
        for text, line, message in (
            ("# Settings\n\n" + block, None, "Add a '## Settings' section"),
            (f"## Settings\n\n{block}\n## Settings\n\n{block}", 7, "Keep one '## Settings' section"),
            (f"## Settings\n\n{block}\n```json\n{{}}\n```\n", 7, "Keep one json code block"),
        ):
            with self.subTest(message=message):
                settings.write_text(text, encoding="utf-8")
                with self.assertRaises(ParseError) as caught:
                    load_configuration(self.root)
                self.assertIn(message, str(caught.exception))
                if line is None:
                    self.assertIn(f"file: {settings}\nline(s): none", str(caught.exception))
                else:
                    self.assertEqual(location(caught.exception), (settings, line))

    def test_reports_a_missing_file_or_directory_by_its_path(self):
        permissions = self.config / "permissions.md"
        permissions.unlink()
        with self.assertRaisesRegex(ValueError, f"{re.escape(str(permissions))}: the configuration file is missing"):
            load_configuration(self.root)
        shutil.rmtree(self.config)
        with self.assertRaisesRegex(ValueError, "the configuration directory is missing"):
            load_configuration(self.root)

    def test_reports_json_syntax_errors_on_the_original_line(self):
        path = self.config / "repository.md"
        path.write_bytes(b"# Settings\r\n\r\n## Settings\r\n\r\n```json\r\n{\r\n  bad\r\n}\r\n```\r\n")
        self.assert_refused(path, 7, "Fix the JSON")

    def test_rejects_duplicate_json_keys_and_non_json_numbers(self):
        path = self.config / "repository.md"
        for payload, message in [
            ('{"formatVersion": 1, "defaultBranch": "main", "defaultBranch": "master"}', "Repeated JSON key"),
            ('{"formatVersion": NaN, "defaultBranch": "master"}', "NaN is not a JSON value"),
        ]:
            with self.subTest(payload=payload):
                path.write_text(f"## Settings\n\n```json\n{payload}\n```\n", encoding="utf-8")
                self.assert_refused(path, 3, message)

    def test_rejects_invalid_field_definitions_and_defaults(self):
        cases = [
            ({"type": "integer", "required": True, "default": True}, "FIELD_CUSTOM.default"),
            ({"type": "boolean", "required": False, "default": "false"}, "FIELD_CUSTOM.default"),
            ({"type": "date", "required": True, "default": "2025-02-29"}, "FIELD_CUSTOM.default"),
            ({"type": "datetime", "required": True, "default": "2026-11-19T09:00:60Z"}, "FIELD_CUSTOM.default"),
            ({"type": "datetime", "required": True, "default": "2026-11-19T09:00:00+01:00"}, "FIELD_CUSTOM.default"),
            ({"type": "string", "required": False, "default": "a\nb"}, "FIELD_CUSTOM.default"),
            ({"type": "enum", "required": False, "values": ["A", "A"]}, "FIELD_CUSTOM.values must be unique"),
            ({"type": "enum", "required": True, "values": ["OPEN"], "default": "DONE"}, "FIELD_CUSTOM.default"),
            ({"type": "enum", "required": False, "values": ["A"],
              "transitions": {"OLD": ["OLD"]}}, "must target current enum values"),
            ({"type": "enum", "required": False, "values": ["A"],
              "transitions": {"A": "A"}}, "must map a previous value to an array"),
            ({"type": "string", "required": False, "transitions": {}}, "only for an enum"),
        ]
        for definition, message in cases:
            with self.subTest(definition=definition):
                path = self.task_schema(FIELD_CUSTOM=definition)
                self.assert_refused(path, 5, message)

    def test_rejects_unsupported_versions_unknown_keys_and_reserved_schema_fields(self):
        settings = _SETTINGS
        for update, message in [
            ({"formatVersion": True}, "Unsupported formatVersion"),
            ({"formatVersion": 2}, "Unsupported formatVersion"),
            ({"extra": 1}, "unknown keys: extra"),
        ]:
            with self.subTest(update=update):
                path = self.write_config("repository.md", "Settings", {**settings, **update})
                self.assert_refused(path, 5, message)

        self.write_config("repository.md", "Settings", settings)
        for name in ("FIELD_ID", "FIELD_STATUS", "FIELD_SHORTNAME", "FIELD_CLOSED_AT"):
            with self.subTest(name=name):
                path = self.task_schema(**{name: {"type": "string", "required": True}})
                self.assert_refused(path, 5, f"{name} is reserved")
        path = self.task_schema(field_lower={"type": "string", "required": True})
        self.assert_refused(path, 5, "Invalid field name 'field_lower'")

    def test_reads_migrations_and_rejects_broken_versions_and_steps(self):
        step = {"fromVersion": 1, "toVersion": 2, "taskWorkflow": {"TODO": "BACKLOG", "-": "DONE"}}
        self.write_config("repository.md", "Settings", {**_SETTINGS, "configVersion": 2, "migrations": [step]})
        settings = load_configuration(self.root).settings
        self.assertEqual(settings.config_version, 2)
        self.assertEqual(settings.migrations[0].renames, {"TODO": "BACKLOG", "-": "DONE"})
        for update, message in (
            ({"configVersion": 0}, "configVersion must be a positive integer"),
            ({"configVersion": True}, "configVersion must be a positive integer"),
            ({"configVersion": 3, "migrations": [{**step, "toVersion": 3}]}, "to the next one"),
            ({"configVersion": 4, "migrations": [step, {**step, "fromVersion": 3, "toVersion": 4}]},
             "must start at configVersion 2"),
            ({"configVersion": 3, "migrations": [step]}, "must end at configVersion 3"),
            ({"configVersion": 2, "migrations": [{**step, "taskWorkflow": {"TODO": 1}}]}, "map task statuses"),
        ):
            with self.subTest(update=update):
                path = self.write_config("repository.md", "Settings", {**_SETTINGS, **update})
                self.assert_refused(path, 5, message)

    def test_checks_literal_git_branch_names(self):
        for branch in ("release/2026.11", "topic/café", "@"):
            with self.subTest(valid=branch):
                self.write_config("repository.md", "Settings", {**_SETTINGS, "defaultBranch": branch})
                self.assertEqual(load_configuration(self.root).settings.default_branch, branch)
        for branch in (
            "release..main", "release/.private", "release/main.lock", "release//main", "release/main.",
            "/main", "release/", "-main", "HEAD", "@{-1}", "release/main~", "release\\main", "main\x00",
        ):
            with self.subTest(invalid=branch):
                path = self.write_config("repository.md", "Settings", {**_SETTINGS, "defaultBranch": branch})
                self.assert_refused(path, 5, "defaultBranch must be a valid Git branch name")

    def test_rejects_wrong_case_paths_case_collisions_and_symlinks(self):
        settings = self.config / "repository.md"
        wrong_case = self.config / "Repository.md"
        settings.rename(self.config / "renaming.md")
        (self.config / "renaming.md").rename(wrong_case)
        with self.assertRaisesRegex(ValueError, f"{re.escape(str(wrong_case))}: rename it to the exact name"):
            load_configuration(self.root)

        if not settings.exists():
            shutil.copy2(wrong_case, settings)
            with self.assertRaisesRegex(ValueError, "its name collides with repository.md"):
                load_configuration(self.root)
        wrong_case.unlink(missing_ok=True)
        shutil.copy2(_STARTER_CONFIG / "repository.md", settings)

        moved = self.root / "real-repository.md"
        settings.rename(moved)
        settings.symlink_to(moved)
        with self.assertRaisesRegex(ValueError, "a configuration path without symlinks"):
            load_configuration(self.root)

    def test_rejects_unpaired_unicode_surrogates_in_schema_values(self):
        for definition in (
            {"type": "string", "required": True, "default": "\ud800"},
            {"type": "enum", "required": True, "values": ["\ud800"], "default": "\ud800"},
            {"type": "enum", "required": False, "values": ["valid"], "transitions": {"\udfff": ["valid"]}},
        ):
            with self.subTest(definition=definition):
                path = self.task_schema(FIELD_CUSTOM=definition)
                self.assert_refused(path, 5)

        self.task_schema(FIELD_CUSTOM={"type": "enum", "required": False, "values": ["🧾"], "default": "🧾"})
        self.assertEqual(load_configuration(self.root).schemas["task"]["FIELD_CUSTOM"].default, "🧾")

    def test_rejects_malformed_grants_and_actions_outside_their_scope(self):
        base = {"subject": "vitek", "scope": "project:FOO", "actions": ["task.edit"]}
        for change, message in [
            ({"subject": ""}, ".subject"),
            ({"scope": "project:foo"}, ".scope"),
            ({"actions": "task.edit"}, "must be an array"),
            ({"actions": ["task.rename"]}, "unknown action"),
            ({"actions": ["permissions.edit"]}, "repository-only action"),
        ]:
            with self.subTest(change=change):
                path = self.write_config("permissions.md", "Grants", {"version": 1, "grants": [{**base, **change}]})
                self.assert_refused(path, 5, message)


class FieldDefinitionTests(unittest.TestCase):
    def test_check_value_accepts_the_type_and_enum_values(self):
        enum = FieldDefinition("enum", True, None, ("TODO", "DONE"))
        enum.check_value("DONE")
        with self.assertRaisesRegex(ValueError, "^'LATER' is not one of the declared values: TODO, DONE$"):
            enum.check_value("LATER")
        for field_type, valid, invalid in (("integer", "-2", "01"), ("boolean", "false", "False"),
                                           ("date", "2024-02-29", "2025-02-29"),
                                           ("datetime", "2026-11-19T09:00:00.1Z", "2026-11-19T09:00:00+01:00")):
            with self.subTest(field_type=field_type):
                definition = FieldDefinition(field_type, False)
                definition.check_value(valid)
                with self.assertRaisesRegex(ValueError, f"is not a {field_type} value"):
                    definition.check_value(invalid)

    def test_check_transition_follows_transitions_and_passes_unchanged_values(self):
        workflow = FieldDefinition("enum", True, None, ("TODO", "DONE"), {"TODO": ("DONE",), "DONE": ()})
        workflow.check_transition("TODO", "DONE")
        workflow.check_transition("DONE", "DONE")
        with self.assertRaisesRegex(ValueError, "not 'DONE' to 'TODO'"):
            workflow.check_transition("DONE", "TODO")
        with self.assertRaisesRegex(ValueError, "not 'RETIRED' to 'TODO'"):
            workflow.check_transition("RETIRED", "TODO")
        FieldDefinition("enum", True, None, ("TODO", "DONE")).check_transition("DONE", "TODO")


class SprintOrderTests(unittest.TestCase):
    def setUp(self):
        temporary = GitDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        shutil.copytree(_STARTER_CONFIG, self.root / "CONFIG")
        self.override = self.root / "projects/FOO/config.md"
        self.override.parent.mkdir(parents=True)

    def write_order(self, data):
        self.override.write_text(f"# FOO settings\n\n## Sprint settings\n\n```json\n{json.dumps(data)}\n```\n",
                                 encoding="utf-8")

    def test_a_project_without_config_uses_the_workflow_order(self):
        storage = ObjectStorage(self.root)
        self.assertEqual(storage.project_sprint_order("FOO"), ("TODO", "IN_PROGRESS", "DONE"))

    def test_an_override_reorders_the_configured_workflow(self):
        (self.root / "CONFIG/repository.md").write_text(
            '## Settings\n\n```json\n{"formatVersion": 1, "defaultBranch": "master", "configVersion": 1, "migrations": [], '
            '"taskWorkflow": {"values": ["BACKLOG", "DOING", "DONE"]}}\n```\n', encoding="utf-8")
        self.write_order({"version": 1, "taskStatusOrder": ["DOING", "BACKLOG", "DONE"]})
        storage = ObjectStorage(self.root)
        self.assertEqual(storage.project_sprint_order("FOO"), ("DOING", "BACKLOG", "DONE"))
        self.assertEqual(storage.project_sprint_order("BAR"), ("BACKLOG", "DOING", "DONE"))

    def test_an_unknown_repeated_or_missing_status_is_reported_at_the_block(self):
        values = ("TODO", "IN_PROGRESS", "DONE")
        for order, message in (
            (["TODO", "IN_PROGRESS", "DONE", "REVIEW"], "taskStatusOrder lists unknown values: 'REVIEW'"),
            (["TODO", "IN_PROGRESS", "DONE", "TODO"], "taskStatusOrder repeats: 'TODO'"),
            (["TODO", "DONE"], "taskStatusOrder misses the workflow values: 'IN_PROGRESS'"),
        ):
            with self.subTest(order=order):
                self.write_order({"version": 1, "taskStatusOrder": order})
                with self.assertRaises(ParseError) as caught:
                    load_sprint_order(self.root, "FOO", values)
                self.assertEqual(location(caught.exception), (self.override, 5))
                self.assertIn(message, str(caught.exception))
        self.write_order({"version": 2, "taskStatusOrder": list(values)})
        with self.assertRaisesRegex(ParseError, "Unsupported sprint settings version"):
            load_sprint_order(self.root, "FOO", values)


if __name__ == "__main__":
    unittest.main()
