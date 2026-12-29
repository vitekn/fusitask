from contextlib import closing
from datetime import datetime, timezone
from itertools import chain, repeat
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from fusitask.card_changes import (
    changed_card_paths, compare_card_items, index_card_items, read_card_pairs, sync_card_changes,
)
from fusitask.change_observer import CardChangeObserver, ChangeContext, EntityChangeDispatcher
from fusitask.drafts import place_draft
from fusitask.git import GitError
from fusitask.migration import migrate_workflow
from fusitask.model.base_types import DocumentText
from fusitask.model.entity_ids import FileId, TaskId, create_id_from_path
from fusitask.model.errors import ParseError
from fusitask.model.fields import Field, field_row
from fusitask.model.object_storage import ObjectStorage
from fusitask.sync.dispatch import sync_links
from fusitask.validate import validate_cards

GIT_STORE = Path(__file__).resolve().parents[1] / "product" / "git-store"
FUSITASK = GIT_STORE / "fusitask.py"


def run_fusitask(repo, *args):
    """Run fusitask.py inside a temporary checkout, against its task-tracking folder."""
    return subprocess.run([sys.executable, str(FUSITASK), "--tracking-root", "task-tracking", *args], cwd=repo,
                          capture_output=True, text=True)


class CardDiscoveryTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name).resolve()
        self.git("init", "-q")
        # The tests compare exact text, also of files that Git writes.
        self.git("config", "core.autocrlf", "false")
        self.tracker = self.repo / "task-tracking"
        shutil.copytree(GIT_STORE / "starter" / "CONFIG", self.tracker / "CONFIG")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def write(self, name, text="draft"):
        path = self.tracker / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return path

    def declare_fields(self, kind, **fields):
        """Write the `CONFIG/<kind>-fields.md` schema declaring `fields`."""
        schema = json.dumps({"version": 1, "fields": fields})
        return self.write(f"CONFIG/{kind}-fields.md", f"# Fields\n\n## Schema\n\n```json\n{schema}\n```\n")

    def configured_store(self):
        """Return a working store whose configuration is already read, so later reads are card reads only."""
        store = ObjectStorage(self.tracker)
        store.configuration
        return store

    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "Initial")

    def test_unborn_branch_includes_staged_and_untracked_cards(self):
        staged = self.write("all_tasks/TASK-FOO-0001.md")
        self.git("add", str(staged))
        names = [
            "all_epics/EPIC-FOO-0001.md", "all_sprints/SPRINT-FOO-0001.md",
            "all_users/Zoë_Silva.md", "projects/FOO/readme.md",
            "projects/FOO/sprints/active.md", "projects/FOO/sprints/completed.md", "projects/FOO/sprints/backlog.md",
        ]
        for name in names:
            self.write(name)
        self.write("projects/FOO/config.md")
        self.write("projects/FOO/sprints/backlog/old.md")
        self.write("archive/all_tasks/TASK-FOO-0003.md")
        self.write(".gitignore", "all_tasks/TASK-FOO-0004.md\n")
        self.write("all_tasks/TASK-FOO-0004.md")
        self.write("../all_tasks/TASK-FOO-0005.md")

        commit, cards = changed_card_paths(self.tracker)
        self.assertIsNone(commit)
        expected = sorted(names + [staged.relative_to(self.tracker).as_posix()])
        self.assertEqual(cards, [(path, "A") for path in expected])

    def test_discovery_uses_the_working_tree_and_pinned_commit(self):
        changed = self.write("all_tasks/TASK-FOO-0001.md")
        deleted = self.write("all_tasks/TASK-FOO-0002.md")
        self.write("all_tasks/TASK-FOO-0003.md")
        self.commit()
        head = self.git("rev-parse", "HEAD")
        changed.write_text("staged", encoding="utf-8")
        self.git("add", str(changed))
        deleted.rename(self.tracker / "all_tasks/TASK-FOO-0004.md")
        self.git("add", "-A")
        self.write("all_users/Ana_Silva.md")
        self.write("all_tasks/TASK-FOO-0003.md", "unstaged")

        commit, cards = changed_card_paths(self.tracker)
        self.assertEqual(commit, head)
        self.assertEqual(cards, [
            ("all_tasks/TASK-FOO-0001.md", "M"), ("all_tasks/TASK-FOO-0002.md", "D"), ("all_tasks/TASK-FOO-0003.md", "M"),
            ("all_tasks/TASK-FOO-0004.md", "A"), ("all_users/Ana_Silva.md", "A"),
        ])

        deleted.write_text("replacement", encoding="utf-8")
        _, cards = changed_card_paths(self.tracker)
        self.assertEqual(dict(cards)["all_tasks/TASK-FOO-0002.md"], "M")

    def test_reads_only_changed_roots_and_reuses_one_checkout(self):
        a = "all_tasks/TASK-FOO-0001.md"
        b = "all_tasks/TASK-FOO-0002.md"
        a_text = "# A\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | Ana_Silva |\n\n## Depends on\n- TASK-FOO-0002\n"
        b_text = "# B\n## Depends on\n- TASK-FOO-0003\n"
        self.write(a, a_text)
        self.write(b, b_text)
        self.commit()
        self.write(a, a_text.replace("Ana_Silva", "Ben_Silva"))
        self.git("add", ".")
        self.write(a, a_text.replace("Ana_Silva", "Cara_Silva"))
        worktrees = self.git("worktree", "list", "--porcelain")
        store = self.configured_store()
        with patch.object(DocumentText, "from_file", wraps=DocumentText.from_file) as read:
            (_, old, working), = read_card_pairs(self.tracker, store)
            # The historical store also reads its revision's CONFIG for the task workflow.
            self.assertEqual([call.args[0] for call in read.call_args_list if call.args[0].parent.name != "CONFIG"],
                             [old.document.file_path, working.document.file_path])
        self.assertEqual(old.document.file_path, old.store.tracking_root / a)
        self.assertEqual(working.document.file_path, self.tracker / a)
        self.assertNotEqual(old.document.file_path, working.document.file_path)
        self.assertEqual(old.field_assignee.assignee.filename, "Ana_Silva.md")
        self.assertFalse(old.field_assignee.has_changes())
        self.assertEqual(working.field_assignee.assignee.filename, "Cara_Silva.md")
        self.assertTrue(working.field_assignee.has_changes())

        self.write(b, b_text.replace("# B", "# Updated B"))
        index = self.git("ls-files", "--stage")
        store = self.configured_store()
        with patch.object(DocumentText, "from_file", wraps=DocumentText.from_file) as read:
            first, second = read_card_pairs(self.tracker, store)
            reads = [call.args[0].parent.name == "CONFIG" for call in read.call_args_list]
            # Four card reads, and the five CONFIG files read once for the shared historical checkout.
            self.assertEqual((reads.count(False), reads.count(True)), (4, 5))
        self.assertEqual(first[1].store.tracking_root, second[1].store.tracking_root)
        self.assertFalse(first[1].document.file_path.exists())
        self.assertEqual(self.git("worktree", "list", "--porcelain"), worktrees)
        self.assertEqual(self.git("ls-files", "--stage"), index)
        self.assertEqual((self.tracker / a).read_text(), a_text.replace("Ana_Silva", "Cara_Silva"))

    def test_link_ids_and_destinations_are_relative_in_both_checkouts(self):
        project_list = "projects/FOO/sprints/active.md"
        profile = "all_users/Zoë_Silva.md"
        sprint = "all_sprints/SPRINT-FOO-0001.md"
        epic = "all_epics/EPIC-FOO-0001.md"
        self.write(sprint, "# Pilot\n")
        self.write(epic, "# Foundation\n")
        list_row = "- SPRINT-FOO-0001\n"
        profile_section = "## Epics\n- EPIC-FOO-0001\n"
        self.write(project_list, "# Active\n" + list_row)
        self.write(profile, "# Zoë\n" + profile_section)
        self.commit()
        self.write(project_list, "# Active sprints\n" + list_row)
        self.write(profile, "# Zoë Silva\n" + profile_section)

        seen = set()
        for lookup, old, working in read_card_pairs(self.tracker):
            source = lookup.path / lookup.filename
            seen.add(source.as_posix())
            self.assertNotEqual(old.document.file_path, working.document.file_path)
            for card in (old, working):
                if source.as_posix() == project_list:
                    link, = card.sprints
                    target, destination = Path(sprint), "../../../" + sprint
                else:
                    link, = card.epics
                    target, destination = Path(epic), "../" + epic
                if card is working:
                    card.write()
                    self.assertIn(f"]({destination})", card.document.file_path.read_text(encoding="utf-8"))
                self.assertEqual(card.id.path / card.id.filename, source)
                self.assertEqual(card.document.file_path, card.store.tracking_root / source)
                self.assertEqual(link.label.path / link.label.filename, target)
                self.assertEqual(link.container_relative_path, source.parent.as_posix())
                entity = link.get_target()
                self.assertIs(entity, card.store.get_object(create_id_from_path(target)))
                self.assertEqual(entity.document.file_path, card.store.tracking_root / target)
        self.assertEqual(seen, {project_list, profile})

    def test_new_roots_only_use_working_store(self):
        self.write("projects/FOO/sprints/backlog.md", "# Backlog\n")
        with patch("fusitask.card_changes.historical_tracking_root") as checkout:
            (identifier, old, working), = read_card_pairs(self.tracker)
            checkout.assert_not_called()
        self.assertIsNone(old)
        self.assertEqual(working.id, identifier)

    def test_indexes_only_source_fields_and_sections_from_each_version(self):
        task = "all_tasks/TASK-FOO-0001.md"
        self.write(task, "# A\n## Fields\n\n| Name | Value |\n| --- | --- |\n| field_assignee | |\n\n## Sprints\n### Active\n")
        self.commit()
        self.write(task, "# A renamed\n## Fields\n## Sprints\n### Backlog\n")
        new = self.write("all_users/Ana_Silva.md", "# Ana Silva\n")
        old, working = index_card_items(read_card_pairs(self.tracker))

        task_id = create_id_from_path(Path(task))
        user_id = create_id_from_path(new.relative_to(self.tracker))
        self.assertNotIn(user_id, old)
        self.assertEqual(working[user_id], {})
        self.assertEqual(set(old[task_id]), {"Fields", "Sprints/Active"})
        fields = old[task_id]["Fields"]
        self.assertEqual(set(fields), {"FIELD_ASSIGNEE"})
        self.assertEqual(fields["FIELD_ASSIGNEE"].field_value.normalized, "")
        self.assertEqual(old[task_id]["Sprints/Active"], {"links": []})
        self.assertEqual(working[task_id], {"Fields": {}, "Sprints/Backlog": {"links": []}})

    def test_index_reuses_ordered_link_lists_and_source_rows(self):
        self.write(
            "all_sprints/SPRINT-FOO-0001.md",
            "# Sprint\n## Tasks\n### TODO\n- TASK-FOO-0002 Assignee:[]\n- TASK-FOO-0001 Assignee:[]\n",
        )
        self.write("projects/FOO/sprints/backlog.md", "# Backlog\n- SPRINT-FOO-0001\n")
        pairs = list(read_card_pairs(self.tracker))
        old, working = index_card_items(pairs)
        (sprint_id, _, sprint), (list_id, _, backlog) = pairs
        self.assertEqual(old, {})
        links = working[sprint_id]["Tasks/TODO"]["links"]
        self.assertIs(links, sprint.document.task_groups["TODO"].parsed_links)
        self.assertEqual([link.label.id for link in links], ["TASK-FOO-0002", "TASK-FOO-0001"])
        self.assertEqual(links[0].original.get_lines(0, -1), [(4, "- TASK-FOO-0002 Assignee:[]\n")])
        self.assertIs(working[list_id]["*"]["links"], backlog.document.sprint_section.parsed_links)

    def test_missing_committed_path_rejected_before_reading_any_root(self):
        self.write("all_tasks/TASK-FOO-0001.md", "# A\n")
        b = self.write("all_tasks/TASK-FOO-0002.md", "# B\n")
        self.commit()
        self.write("all_tasks/TASK-FOO-0001.md", "# Edited A\n")
        b.unlink()
        for renamed in (False, True):
            with self.subTest(renamed=renamed), patch.object(DocumentText, "from_file") as read:
                if renamed:
                    self.write("all_tasks/TASK-FOO-0003.md", "# B\n")
                with self.assertRaisesRegex(ValueError, "all_tasks/TASK-FOO-0002.md"):
                    next(read_card_pairs(self.tracker))
                read.assert_not_called()

    def test_compare_reports_assignee_values_and_distinguishes_empty_from_absent(self):
        task = "all_tasks/TASK-FOO-0001.md"
        header = "# A\n## Fields\n\n| Name | Value |\n| --- | --- |\n"
        self.write(task, header + "| FIELD_ASSIGNEE | Ana_Silva |\n")
        self.write("all_users/Ana_Silva.md", "# Ana Silva\n")
        self.write("all_users/Ben_Silva.md", "# Ben Silva\n")
        self.commit()
        for value in (None, "", "Ben_Silva"):
            with self.subTest(value=value):
                row = None if value is None else f"| FIELD_ASSIGNEE | {value} |"
                self.write(task, header if row is None else header + row + "\n")
                with self.assertLogs("fusitask.card_changes", level="INFO") as log:
                    compare_card_items(*index_card_items(read_card_pairs(self.tracker)))
                self.assertEqual([r.getMessage() for r in log.records], [
                    "on_field_changed entity=TASK-FOO-0001 section='Fields' field=FIELD_ASSIGNEE "
                    f"old='Ana_Silva' new={value!r}"
                ])

    def test_field_reporting_uses_the_field_name_and_owning_card_type(self):
        assignee = "| FIELD_ASSIGNEE | Ana_Silva |\n"
        self.write("all_users/Ana_Silva.md", "# Ana Silva\n")
        self.write("all_epics/EPIC-FOO-0001.md", "# Epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n" + assignee)
        self.write("projects/FOO/readme.md", "# Project\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_SHORTNAME | FOO |\n" + assignee)
        self.write("all_sprints/SPRINT-FOO-0001.md", "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n" + assignee)
        with self.assertLogs("fusitask.card_changes", level="INFO") as log:
            compare_card_items(*index_card_items(read_card_pairs(self.tracker)))
        self.assertCountEqual([row.getMessage() for row in log.records], [
            "on_field_changed entity=EPIC-FOO-0001 section='Fields' field=FIELD_ASSIGNEE "
            "old=None new='Ana_Silva'",
            "on_field_changed entity=PROJECT-FOO section='Fields' field=FIELD_ASSIGNEE "
            "old=None new='Ana_Silva'",
            "on_field_changed entity=PROJECT-FOO section='Fields' field=FIELD_SHORTNAME old=None new='FOO'",
            "on_field_changed entity=SPRINT-FOO-0001 section='Fields' field=FIELD_ASSIGNEE old=None new='Ana_Silva'",
            *(f"on_card_added entity={entity}" for entity in ("ANA_SILVA", "EPIC-FOO-0001", "PROJECT-FOO", "SPRINT-FOO-0001")),
        ])

    def test_observer_passes_both_source_fields_to_the_working_entity_once(self):
        task = "all_tasks/TASK-FOO-0001.md"
        header = "# A\n## Fields\n\n| Name | Value |\n| --- | --- |\n"
        self.write(task, header + "| FIELD_ASSIGNEE | Ana_Silva |\n")
        self.commit()
        self.write(task, header + "| FIELD_ASSIGNEE | Ben_Silva |\n")
        old, working = index_card_items(read_card_pairs(self.tracker))
        identifier, card = next(iter(working.items()))
        with (patch.object(card.entity, "on_field_changed") as handler,
              patch("fusitask.change_observer.sync_field") as sync):
            with self.assertNoLogs("fusitask.card_changes", level="INFO"):
                compare_card_items(old, working)
        fields = (old[identifier]["Fields"]["FIELD_ASSIGNEE"], card["Fields"]["FIELD_ASSIGNEE"], True)
        handler.assert_called_once_with(*fields)
        sync.assert_called_once_with(card.entity, *fields)

    def test_a_field_change_without_a_handler_is_only_logged(self):
        self.write("projects/FOO/sprints/backlog.md", "# Backlog\n")
        (_, _, backlog), = list(read_card_pairs(self.tracker))
        field = Field(DocumentText.from_text("| FIELD_ASSIGNEE | |"))
        with self.assertLogs("fusitask.card_changes", level="INFO") as log:
            EntityChangeDispatcher().on_field_changed(None, field, ChangeContext(backlog, "Fields", False))
        self.assertEqual(log.output, ["INFO:fusitask.card_changes:on_field_changed entity=SPRINTLIST-FOO-BACKLOG "
                                      "section='Fields' field=FIELD_ASSIGNEE old=None new=''"])

    def test_task_status_appends_moved_rows_in_each_active_sprint(self):
        backlinks = (
            "## Sprints\n### Active\n- SPRINT-FOO-0001\n- SPRINT-FOO-0002\n"
            "### Completed\n- SPRINT-FOO-0003\n### Backlog\n- SPRINT-FOO-0004\n"
        )
        tasks = [self.write(f"all_tasks/TASK-FOO-{number:04}.md",
                            f"# Task {number}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n" + backlinks)
                 for number in (1, 2)]
        moved_row = "- TASK-FOO-0002 Assignee:[Ana_Silva]\n"
        canonical_row = "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Task 2 Assignee:[Ana_Silva]\n"
        sprint_tasks = (
            f"## Tasks\n### TODO\n{moved_row}- TASK-FOO-0001 Assignee:[]\n"
            "### DONE\n- TASK-FOO-0003 Assignee:[]\n"
        )
        sprints = [
            self.write(f"all_sprints/SPRINT-FOO-{number:04}.md",
                       f"# Sprint {number}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | {state} |\n"
                       "| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n| FIELD_DURATION | P7D |\n" + sprint_tasks)
            for number, state in enumerate(("RUNNING", "RUNNING", "CLOSED", "OPEN"), start=1)
        ]
        before = [file.read_bytes() for file in sprints]
        self.commit()
        for task in tasks:
            task.write_text(task.read_text(encoding="utf-8").replace("| TODO |", "| DONE |"), encoding="utf-8")

        old, working = index_card_items(read_card_pairs(self.tracker))
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            compare_card_items(old, working)
        task = next(iter(working.values())).entity
        for index, file in enumerate(sprints):
            sprint = task.store.get_object(create_id_from_path(file.relative_to(self.tracker)))
            if index < 2:
                self.assertEqual(sprint.groups["TODO"], [])
                self.assertEqual([link.label.id for link in sprint.groups["DONE"]],
                                 ["TASK-FOO-0003", "TASK-FOO-0001", "TASK-FOO-0002"])
                # A moved row is written in canonical form and keeps its own assignee marker.
                self.assertEqual(sprint.groups["DONE"][2].original.get_text(), canonical_row.rstrip("\n"))
                self.assertEqual([link.label.id for link in sprint.document.task_groups["TODO"].parsed_links],
                                 ["TASK-FOO-0002", "TASK-FOO-0001"])
            else:
                self.assertEqual([link.label.id for link in sprint.groups["TODO"]], ["TASK-FOO-0002", "TASK-FOO-0001"])
            self.assertEqual(file.read_bytes(), before[index])
            if index < 2:
                sprint.write()
                self.assertIn("### DONE\n- TASK-FOO-0003 Assignee:[]\n"
                              "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task 1 Assignee:[]\n"
                              + canonical_row, file.read_text(encoding="utf-8"))

    def running_sprint(self, number, groups):
        """Write a running sprint card with the `### <status>` groups text `groups`."""
        return self.write(f"all_sprints/SPRINT-FOO-{number:04}.md",
                          f"# Sprint {number}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | SPRINT-FOO-{number:04} |\n"
                          "| FIELD_STATE | RUNNING |\n| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n| FIELD_DURATION | P7D |\n"
                          f"| FIELD_END_TIME | 2026-11-30T09:00:00Z |\n| FIELD_CLOSED_AT | |\n\n## Description\n"
                          f"## Tasks\n{groups}")

    def test_sprint_groups_follow_the_sprint_state_and_the_project_order(self):
        self.write("projects/FOO/config.md",
                   '## Sprint settings\n\n```json\n{"version": 1, "taskStatusOrder": ["DONE", "TODO", "IN_PROGRESS"]}\n```\n')
        foo = self.running_sprint(1, "### TODO\n### DONE\n")
        bar = self.write("all_sprints/SPRINT-BAR-0001.md",
                         self.running_sprint(2, "### DONE\n### TODO\n").read_text(encoding="utf-8")
                         .replace("SPRINT-FOO-0002", "SPRINT-BAR-0001"))
        backlog = self.write("all_sprints/SPRINT-FOO-0003.md",
                             "# Backlog\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | OPEN |\n\n## Tasks\n### DONE\n### TODO\n")
        completed = self.write("all_sprints/SPRINT-FOO-0004.md",
                               "# Done\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | CLOSED |\n\n## Tasks\n### DONE\n### TODO\n")
        storage = ObjectStorage(self.tracker)
        for path, groups in (
            # A running sprint takes its project's order; another project keeps the workflow order.
            (foo, "### DONE\n### TODO\n### IN_PROGRESS\n"),
            (bar, "### TODO\n### IN_PROGRESS\n### DONE\n"),
            # A backlog sprint keeps its written order and appends the missing values; a completed one appends none.
            (backlog, "### DONE\n### TODO\n### IN_PROGRESS\n"),
            (completed, "### DONE\n### TODO\n"),
        ):
            with self.subTest(path=path.name):
                storage.get_object(create_id_from_path(path.relative_to(self.tracker))).write()
                self.assertTrue(path.read_text(encoding="utf-8").endswith(f"## Tasks\n{groups}"))

    V2_SETTINGS = ('## Settings\n\n```json\n{"formatVersion": 1, "defaultBranch": "master", "configVersion": 2, '
                   '"taskWorkflow": {"values": ["BACKLOG", "DONE", "REVIEW"], "default": "BACKLOG", '
                   '"transitions": {"BACKLOG": ["DONE"], "DONE": ["REVIEW"]}}, '
                   '"migrations": [{"fromVersion": 1, "toVersion": 2, "taskWorkflow": %s}]}\n```\n')

    def test_a_raised_config_version_migrates_tasks_sprints_and_project_orders(self):
        def row(number):
            return f"- [TASK-FOO-{number:04}](../all_tasks/TASK-FOO-{number:04}.md) Task {number} Assignee:[]\n"

        # As on Windows by default, a checkout of HEAD gets other line endings than the working files.
        self.git("config", "core.autocrlf", "true")
        for number, status, sprint in ((1, "TODO", "Active\n- SPRINT-FOO-0001"),
                                       (2, "IN_PROGRESS", "Active\n- SPRINT-FOO-0001"),
                                       (3, "DONE", "Active\n- SPRINT-FOO-0001"),
                                       (4, "TODO", "Completed\n### Backlog\n- SPRINT-FOO-0002"),
                                       (5, "IN_PROGRESS", "Completed\n### Backlog\n- SPRINT-FOO-0002"),
                                       (6, "IN_PROGRESS", "Completed\n- SPRINT-FOO-0003")):
            self.write(f"all_tasks/TASK-FOO-{number:04}.md",
                       f"# Task {number}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | {status} |\n\n## Sprints\n### {sprint}\n")
        running = self.running_sprint(1, f"### TODO\n{row(1)}### IN_PROGRESS\n{row(2)}### DONE\n{row(3)}")
        backlog = self.write("all_sprints/SPRINT-FOO-0002.md",
                             "# Later\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | SPRINT-FOO-0002 |\n| FIELD_STATE | OPEN |\n\n## Tasks\n"
                             f"### TODO\n{row(4)}### IN_PROGRESS\n{row(5)}### DONE\n")
        completed = self.write("all_sprints/SPRINT-FOO-0003.md",
                               "# Done\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | SPRINT-FOO-0003 |\n| FIELD_STATE | CLOSED |\n"
                               "| FIELD_START_TIME | |\n| FIELD_DURATION | |\n| FIELD_END_TIME | |\n| FIELD_CLOSED_AT | |\n\n"
                               "## Description\n## Tasks\n"
                               f"### TODO\n### IN_PROGRESS\n{row(6)}### DONE\n")
        order = self.write("projects/FOO/config.md", '## Sprint settings\n\n```json\n'
                           '{"version": 1, "taskStatusOrder": ["DONE", "IN_PROGRESS", "TODO"]}\n```\n')
        self.commit()
        completed_text = completed.read_text(encoding="utf-8")

        self.write("CONFIG/repository.md", self.V2_SETTINGS % '{"TODO": "BACKLOG", "-": "DONE"}')
        list(sync_card_changes(self.tracker))
        statuses = {number: re.search(r"\| FIELD_STATUS \| (\w+) \|", (self.tracker / f"all_tasks/TASK-FOO-{number:04}.md")
                                      .read_text(encoding="utf-8"))[1] for number in range(1, 7)}
        self.assertEqual(statuses, {1: "BACKLOG", 2: "DONE", 3: "DONE", 4: "BACKLOG", 5: "DONE", 6: "DONE"})
        # The running sprint follows the migrated project order; the backlog one keeps its place for a rename.
        self.assertTrue(running.read_text(encoding="utf-8").endswith(
            f"## Tasks\n### DONE\n{row(3)}{row(2)}### BACKLOG\n{row(1)}### REVIEW\n"))
        self.assertTrue(backlog.read_text(encoding="utf-8").endswith(
            f"## Tasks\n### BACKLOG\n{row(4)}### DONE\n{row(5)}### REVIEW\n"))
        self.assertEqual(completed.read_text(encoding="utf-8"), completed_text)
        self.assertIn('"taskStatusOrder": ["DONE", "BACKLOG", "REVIEW"]', order.read_text(encoding="utf-8"))
        self.assertEqual(validate_cards(self.tracker)[1], [])

        texts = {path: path.read_text(encoding="utf-8") for path in self.tracker.rglob("*.md")}
        list(sync_card_changes(self.tracker))
        self.assertEqual({path: path.read_text(encoding="utf-8") for path in self.tracker.rglob("*.md")}, texts)

    def test_a_broken_migration_is_reported_at_the_settings_block_before_writing(self):
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n")
        self.commit()
        settings = self.write("CONFIG/repository.md", self.V2_SETTINGS % '{"WAITING": "BACKLOG"}')
        with self.assertRaisesRegex(ParseError, "working CONFIG: \nfile: .*repository.md\nline\\(s\\): 3 - 5") as caught:
            list(sync_card_changes(self.tracker))
        self.assertIn("migrations rename WAITING, which the committed taskWorkflow lacks", str(caught.exception))
        self.assertTrue(settings.is_file())
        self.assertEqual(task.read_text(encoding="utf-8"), "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n")

    def settings(self, values, version=1, migrations="[]"):
        """Write `CONFIG/repository.md` with the task workflow `values`, `configVersion` `version`, and `migrations`."""
        return self.write("CONFIG/repository.md", '## Settings\n\n```json\n{"formatVersion": 1, "defaultBranch": '
                          f'"master", "configVersion": {version}, "taskWorkflow": {{"values": {json.dumps(values)}}}, '
                          f'"migrations": {migrations}}}\n```\n')

    def assert_an_added_status_gets_a_group(self, version, migrations):
        """Add `REVIEW` with `configVersion` `version` and `migrations`, and check the sprints and the project order."""
        def row(number):
            return f"- [TASK-FOO-{number:04}](../all_tasks/TASK-FOO-{number:04}.md) Task {number} Assignee:[]\n"

        for number, status, sprint in ((1, "TODO", "Active\n- SPRINT-FOO-0001"),
                                       (2, "IN_PROGRESS", "Active\n- SPRINT-FOO-0001"),
                                       (3, "DONE", "Completed\n### Backlog\n- SPRINT-FOO-0002")):
            self.write(f"all_tasks/TASK-FOO-{number:04}.md",
                       f"# Task {number}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-{number:04} |\n| FIELD_ASSIGNEE | |\n"
                       f"| FIELD_STATUS | {status} |\n\n## Sprints\n### {sprint}\n")
        running = self.running_sprint(1, f"### TODO\n{row(1)}### IN_PROGRESS\n{row(2)}### DONE\n")
        backlog = self.write("all_sprints/SPRINT-FOO-0002.md",
                             "# Later\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | SPRINT-FOO-0002 |\n| FIELD_STATE | OPEN |\n\n## Tasks\n"
                             f"### DONE\n{row(3)}### TODO\n### IN_PROGRESS\n")
        completed = self.write("all_sprints/SPRINT-FOO-0003.md",
                               "# Done\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | SPRINT-FOO-0003 |\n| FIELD_STATE | CLOSED |\n"
                               "| FIELD_START_TIME | |\n| FIELD_DURATION | |\n| FIELD_END_TIME | |\n| FIELD_CLOSED_AT | |\n\n"
                               "## Description\n## Tasks\n### TODO\n### IN_PROGRESS\n### DONE\n")
        order = self.write("projects/BAR/config.md", '## Sprint settings\n\n```json\n'
                           '{"version": 1, "taskStatusOrder": ["DONE", "IN_PROGRESS", "TODO"]}\n```\n')
        self.commit()
        completed_text = completed.read_text(encoding="utf-8")

        self.settings(["TODO", "IN_PROGRESS", "REVIEW", "DONE"], version, migrations)
        list(sync_card_changes(self.tracker))
        # A running sprint without a project order takes the workflow order; a backlog one appends.
        self.assertTrue(running.read_text(encoding="utf-8").endswith(
            f"## Tasks\n### TODO\n{row(1)}### IN_PROGRESS\n{row(2)}### REVIEW\n### DONE\n"))
        self.assertTrue(backlog.read_text(encoding="utf-8").endswith(
            f"## Tasks\n### DONE\n{row(3)}### TODO\n### IN_PROGRESS\n### REVIEW\n"))
        self.assertEqual(completed.read_text(encoding="utf-8"), completed_text)
        self.assertIn('"taskStatusOrder": ["DONE", "IN_PROGRESS", "TODO", "REVIEW"]', order.read_text(encoding="utf-8"))
        self.assertEqual(validate_cards(self.tracker)[1], [])

    def test_an_added_status_with_an_unchanged_config_version_gets_a_group(self):
        self.assert_an_added_status_gets_a_group(1, "[]")

    def test_an_added_status_with_an_empty_migration_step_gets_a_group(self):
        self.assert_an_added_status_gets_a_group(2, '[{"fromVersion": 1, "toVersion": 2, "taskWorkflow": {}}]')

    def test_a_dropped_or_renamed_status_with_an_unchanged_config_version_is_reported_before_writing(self):
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n")
        sprint = self.running_sprint(1, "### TODO\n### IN_PROGRESS\n### DONE\n")
        self.commit()
        texts = {path: path.read_text(encoding="utf-8") for path in (task, sprint)}
        for values, dropped in ((["TODO", "DONE"], "IN_PROGRESS"), (["BACKLOG", "IN_PROGRESS", "DONE"], "TODO")):
            self.settings(values)
            with self.subTest(dropped=dropped), \
                    self.assertRaisesRegex(ParseError, "working CONFIG: \nfile: .*repository.md\nline\\(s\\): 3 - 5") as caught:
                list(sync_card_changes(self.tracker))
            self.assertIn(f"taskWorkflow drops {dropped}: raise configVersion and add a migrations step",
                          str(caught.exception))
            self.assertEqual({path: path.read_text(encoding="utf-8") for path in texts}, texts)

    def test_a_migration_with_another_tracker_change_is_reported_before_writing(self):
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n")
        sprint = self.running_sprint(1, "### TODO\n### IN_PROGRESS\n### DONE\n")
        self.commit()
        task.write_text("# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | IN_PROGRESS |\n", encoding="utf-8")
        self.write("all_tasks/TASK-FOO-0002.md", "# New\n")
        # The migration also rewrites this sprint, so only its description tells the edit apart.
        sprint.write_text(sprint.read_text(encoding="utf-8").replace("## Description\n", "## Description\nGoal\n"),
                          encoding="utf-8")
        sprint_text = sprint.read_text(encoding="utf-8")
        self.settings(["TODO", "IN_PROGRESS", "REVIEW", "DONE"])
        with self.assertRaisesRegex(ParseError, "working CONFIG: \nfile: .*repository.md\nline\\(s\\): 3 - 5") as caught:
            list(sync_card_changes(self.tracker))
        self.assertIn("commit the taskWorkflow change alone, without all_sprints/SPRINT-FOO-0001.md, "
                      "all_tasks/TASK-FOO-0001.md, all_tasks/TASK-FOO-0002.md.", str(caught.exception))
        self.assertEqual(sprint.read_text(encoding="utf-8"), sprint_text)

    def test_a_migration_with_a_change_to_a_card_with_a_non_ascii_name_is_reported_before_writing(self):
        # Git quotes these names in line-based output by default.
        self.git("config", "core.quotePath", "true")
        self.write("all_users/José_Silva.md", "# José Silva\n")
        self.running_sprint(1, "### TODO\n### IN_PROGRESS\n### DONE\n")
        self.commit()
        for change, name in (("edited", "all_users/José_Silva.md"), ("untracked", "all_users/Zoë_Ng.md")):
            with self.subTest(change=change):
                self.write(name, "# Renamed\n")
                self.settings(["TODO", "IN_PROGRESS", "REVIEW", "DONE"])
                texts = {path: path.read_bytes() for path in self.tracker.rglob("*.md")}
                with self.assertRaisesRegex(ParseError, "working CONFIG: \nfile: .*repository.md\nline\\(s\\): 3 - 5") as caught:
                    list(sync_card_changes(self.tracker))
                self.assertIn(f"commit the taskWorkflow change alone, without {name}.", str(caught.exception))
                self.assertEqual({path: path.read_bytes() for path in self.tracker.rglob("*.md")}, texts)
                self.git("checkout", "--", ".")

    def test_a_running_sprint_edit_and_a_task_status_change_apply_in_one_commit(self):
        self.write("all_tasks/TASK-FOO-0001.md",
                   "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n| FIELD_ASSIGNEE | |\n| FIELD_STATUS | TODO |\n\n"
                   "## Sprints\n### Active\n- SPRINT-FOO-0001\n")
        row = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task Assignee:[]\n"
        sprint = self.running_sprint(1, f"### TODO\n{row}### IN_PROGRESS\n### DONE\n")
        self.commit()
        # The sprint root is written first, while its unchanged row still sits under the committed status.
        sprint.write_text(sprint.read_text(encoding="utf-8").replace("## Description\n", "## Description\nGoal\n"),
                          encoding="utf-8", newline="\n")
        task = self.tracker / "all_tasks/TASK-FOO-0001.md"
        task.write_text(task.read_text(encoding="utf-8").replace("| TODO |", "| DONE |"), encoding="utf-8", newline="\n")
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertTrue(sprint.read_text(encoding="utf-8").endswith(
            f"## Description\nGoal\n## Tasks\n### TODO\n### IN_PROGRESS\n### DONE\n{row}"))
        self.assertEqual(validate_cards(self.tracker)[1], [])

    def test_a_row_moved_in_one_running_sprint_moves_in_the_others(self):
        self.write("all_tasks/TASK-FOO-0001.md",
                   "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n| FIELD_ASSIGNEE | |\n| FIELD_STATUS | TODO |\n\n"
                   "## Sprints\n### Active\n- SPRINT-FOO-0001\n- SPRINT-FOO-0002\n")
        row = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task Assignee:[]\n"
        first = self.running_sprint(1, f"### TODO\n{row}### IN_PROGRESS\n### DONE\n")
        second = self.running_sprint(2, f"### TODO\n{row}### IN_PROGRESS\n### DONE\n")
        self.commit()
        first.write_text(first.read_text(encoding="utf-8").replace(f"### TODO\n{row}", "### TODO\n")
                         .replace("### DONE\n", f"### DONE\n{row}"), encoding="utf-8")
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        task = (self.tracker / "all_tasks/TASK-FOO-0001.md").read_text(encoding="utf-8")
        self.assertIn("| FIELD_STATUS | DONE |", task)
        self.assertTrue(second.read_text(encoding="utf-8").endswith(f"### TODO\n### IN_PROGRESS\n### DONE\n{row}"))
        self.assertEqual(validate_cards(self.tracker)[1], [])

        self.commit()
        first.write_text(first.read_text(encoding="utf-8").replace(f"### DONE\n{row}", "### DONE\n")
                         .replace("### TODO\n", f"### TODO\n{row}"), encoding="utf-8")
        # A shorthand row is an inserted line, so Git marks the move into IN_PROGRESS as an edit.
        second.write_text(second.read_text(encoding="utf-8").replace(f"### DONE\n{row}", "### DONE\n")
                          .replace("### IN_PROGRESS\n", "### IN_PROGRESS\n- TASK-FOO-0001 Assignee:[]\n"),
                          encoding="utf-8")
        with self.assertRaisesRegex(ParseError, "conflicts with the change in task TASK-FOO-0001"):
            list(sync_card_changes(self.tracker))

    def test_the_checker_reports_a_running_sprint_row_outside_its_task_status_group(self):
        self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | DONE |\n")
        row = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task Assignee:[]\n"
        self.running_sprint(1, f"### TODO\n{row}### IN_PROGRESS\n### DONE\n")
        diagnostic, = validate_cards(self.tracker)[1]
        self.assertIn(f"line(s): 16 - 16\n{row}mismatches the pattern: the row under ### DONE, the status of "
                      "TASK-FOO-0001", diagnostic)

    def test_the_checker_reports_a_sprint_schedule_that_does_not_add_up(self):
        sprint = self.running_sprint(1, "### TODO\n### IN_PROGRESS\n### DONE\n")
        sprint.write_text(sprint.read_text(encoding="utf-8").replace("2026-11-30", "2026-12-01"), encoding="utf-8")
        self.commit()
        diagnostic, = validate_cards(self.tracker)[1]
        self.assertIn("line(s): 3 - 12\n", diagnostic)
        self.assertIn("FIELD_END_TIME must equal FIELD_START_TIME plus FIELD_DURATION", diagnostic)

    def test_a_status_group_outside_the_workflow_stays_in_a_completed_sprint_and_is_reported_elsewhere(self):
        review = "### REVIEW\n- TASK-FOO-0001 Assignee:[]\n"
        sprint = self.write("all_sprints/SPRINT-FOO-0001.md",
                            "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | SPRINT-FOO-0001 |\n| FIELD_STATE | CLOSED |\n"
                            "| FIELD_START_TIME | |\n| FIELD_DURATION | |\n| FIELD_END_TIME | |\n| FIELD_CLOSED_AT | |\n\n"
                            f"## Description\n## Tasks\n### TODO\n### IN_PROGRESS\n### DONE\n{review}")
        self.write("all_tasks/TASK-FOO-0001.md", "# Task\n")
        storage = ObjectStorage(self.tracker)
        completed = storage.get_object(create_id_from_path(Path("all_sprints/SPRINT-FOO-0001.md")))
        completed.write()
        self.assertTrue(sprint.read_text(encoding="utf-8").endswith("## Tasks\n### TODO\n### IN_PROGRESS\n### DONE\n"
                                                                    "### REVIEW\n- [TASK-FOO-0001](../all_tasks/"
                                                                    "TASK-FOO-0001.md) Task Assignee:[]\n"))
        for state in ("OPEN", "RUNNING"):
            with self.subTest(state=state):
                sprint.write_text(sprint.read_text(encoding="utf-8").replace("| CLOSED |", f"| {state} |"), encoding="utf-8", newline="\n")
                if state == "RUNNING":
                    sprint.write_text(sprint.read_text(encoding="utf-8").replace(
                        "| FIELD_START_TIME | |\n| FIELD_DURATION | |", "| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n"
                        "| FIELD_DURATION | P7D |"), encoding="utf-8", newline="\n")
                diagnostic, = [message for message in validate_cards(self.tracker)[1] if "REVIEW" in message]
                self.assertIn("line(s): 18 - 18\n### REVIEW\nmismatches the pattern: a status group named after a "
                              "workflow value: TODO, IN_PROGRESS, DONE", diagnostic)
                sprint.write_text(sprint.read_text(encoding="utf-8").replace(f"| {state} |", "| CLOSED |"),
                                  encoding="utf-8")

    def test_the_configured_workflow_sets_task_statuses_their_default_and_transitions(self):
        self.write("CONFIG/repository.md", '## Settings\n\n```json\n{"formatVersion": 1, "defaultBranch": "master", "configVersion": 1, "migrations": [], '
                   '"taskWorkflow": {"values": ["BACKLOG", "DOING", "DONE"], "default": "BACKLOG", '
                   '"transitions": {"BACKLOG": ["DOING"], "DOING": ["DONE"]}}}\n```\n')
        self.write("all_tasks/TASK-FOO-0002.md", "# Without status\n")
        self.write("all_tasks/TASK-FOO-0003.md", "# Old status\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n")
        storage = ObjectStorage(self.tracker)
        task = storage.get_object(create_id_from_path(Path("all_tasks/TASK-FOO-0002.md")))
        self.assertEqual(task.field_status.status.normalized, "BACKLOG")
        diagnostic, = validate_cards(self.tracker)[1]
        self.assertIn("line(s): 6 - 6\n| FIELD_STATUS | TODO |\nmismatches the pattern: 'TODO' is not one of the "
                      "declared values", diagnostic)
        (self.tracker / "all_tasks/TASK-FOO-0003.md").unlink()

        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | BACKLOG |\n\n"
                          "## Sprints\n### Active\n- SPRINT-FOO-0001\n")
        row = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task Assignee:[]\n"
        sprint = self.running_sprint(1, f"### BACKLOG\n{row}### DOING\n### DONE\n")
        self.commit()
        task.write_text(task.read_text(encoding="utf-8").replace("| BACKLOG |", "| DONE |"), encoding="utf-8", newline="\n")
        with self.assertRaisesRegex(ParseError, "line\\(s\\): 6 - 6\n\\| FIELD_STATUS \\| DONE \\|\nmismatches "
                                    "the pattern: a transition the workflow allows, not 'BACKLOG' to 'DONE'"):
            list(sync_card_changes(self.tracker))
        self.git("checkout", "--", ".")

        sprint.write_text(sprint.read_text(encoding="utf-8").replace(f"### BACKLOG\n{row}", "### BACKLOG\n")
                          .replace("### DONE\n", f"### DONE\n{row}"), encoding="utf-8", newline="\n")
        expected = (f"line(s): 18 - 18\n{row}mismatches the pattern: "
                    "a transition the workflow allows, not 'BACKLOG' to 'DONE'")
        with self.assertRaisesRegex(ParseError, re.escape(expected)):
            list(sync_card_changes(self.tracker))
        self.git("checkout", "--", ".")

        # An allowed transition moves the row, and an unchanged value passes.
        task.write_text(task.read_text(encoding="utf-8").replace("| BACKLOG |", "| DOING |"), encoding="utf-8")
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertTrue(sprint.read_text(encoding="utf-8").endswith(f"### BACKLOG\n### DOING\n{row}### DONE\n"))

    def test_task_status_deletion_or_empty_value_moves_the_task_to_todo(self):
        task = "all_tasks/TASK-FOO-0001.md"
        heading = "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n"
        backlink = "## Sprints\n### Active\n- SPRINT-FOO-0001\n"
        self.write(task, heading + "| FIELD_STATUS | DONE |\n" + backlink)
        self.write("all_sprints/SPRINT-FOO-0001.md",
                   "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n\n## Tasks\n### DONE\n- TASK-FOO-0001 Assignee:[]\n")
        self.commit()
        for status_row in ("", "| FIELD_STATUS | |\n"):
            with self.subTest(status_row=status_row):
                self.write(task, heading + status_row + backlink)
                old, working = index_card_items(read_card_pairs(self.tracker))
                with self.assertLogs("fusitask.card_changes", level="INFO"):
                    compare_card_items(old, working)
                (card,) = working.values()
                task_entity = card.entity
                sprint = task_entity.active_sprints[0].get_target()
                self.assertEqual(task_entity.field_status.status.normalized, "TODO")
                self.assertEqual(sprint.groups["DONE"], [])
                self.assertEqual([link.label.id for link in sprint.groups["TODO"]], ["TASK-FOO-0001"])

    def test_assignee_edits_update_task_user_cards_and_all_linked_sprints(self):
        task_path = "all_tasks/TASK-FOO-0001.md"
        task_header = "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n"
        memberships = (
            "## Sprints\n### Active\n- SPRINT-FOO-0001\n### Backlog\n- SPRINT-FOO-0002\n"
            "### Completed\n- SPRINT-FOO-0003\n"
        )
        task_file = self.write(task_path, task_header + "| FIELD_ASSIGNEE | Ana_Silva |\n" + memberships)
        task_link = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task"
        other_task_link = "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Other task"
        self.write("all_tasks/TASK-FOO-0002.md", "# Other task\n")
        ana = self.write("all_users/Ana_Silva.md", f"# Ana\n## Tasks\n{task_link}\n{other_task_link}\n")
        cara = self.write("all_users/Cara_Silva.md", "# Cara\n")
        sprints = [
            self.write(
                f"all_sprints/SPRINT-FOO-{number:04}.md",
                f"# Sprint {number}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | {state} |\n"
                "| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n| FIELD_DURATION | P7D |\n\n"
                f"## Tasks\n### TODO\n{task_link} Assignee:[Ana_Silva]\n",
            )
            for number, state in enumerate(("RUNNING", "OPEN", "CLOSED"), start=1)
        ]
        self.commit()

        previous = "Ana_Silva"
        for origin, assignee in ((task_file, "Cara_Silva"), (task_file, ""), (sprints[0], "Ana_Silva"),
                                 (sprints[1], "Cara_Silva"), (sprints[1], "")):
            with self.subTest(origin=origin.name, assignee=assignee):
                if origin == task_file:
                    old_text, new_text = (field_row("FIELD_ASSIGNEE", value) for value in (previous, assignee))
                else:
                    old_text, new_text = (f"Assignee:[{value}]" for value in (previous, assignee))
                origin.write_text(origin.read_text(encoding="utf-8").replace(old_text, new_text), encoding="utf-8")
                if origin == sprints[0]:
                    backlog_text = sprints[1].read_text(encoding="utf-8").replace(" Task Assignee:", " Old title Assignee:")
                    sprints[1].write_text(backlog_text, encoding="utf-8")
                old, working = index_card_items(read_card_pairs(self.tracker))
                compare_card_items(old, working)
                card = next(iter(working.values()))
                task_id = create_id_from_path(Path(task_path))
                card.entity.store.get_object(task_id).write()
                self.assertIn(field_row("FIELD_ASSIGNEE", assignee), task_file.read_text(encoding="utf-8"))
                for user_path in (ana, cara):
                    user_id = create_id_from_path(user_path.relative_to(self.tracker))
                    card.entity.store.get_object(user_id).write()
                    user_text = user_path.read_text(encoding="utf-8")
                    self.assertEqual(user_text.count(task_link), int(user_path.stem == assignee))
                    if user_path == ana:
                        self.assertIn(other_task_link, user_text)
                for path in sprints:
                    with self.subTest(sprint=path.name):
                        sprint_id = create_id_from_path(path.relative_to(self.tracker))
                        card.entity.store.get_object(sprint_id).write()
                        self.assertIn(f"### TODO\n{task_link} Assignee:[{assignee}]\n", path.read_text(encoding="utf-8"))
                self.commit()
                previous = assignee

    def compare_in_processes(self):
        """Yield the result of `fusitask.py --compare` on the same edit in processes with different string hashes."""
        edited = {path: path.read_bytes() for path in self.tracker.rglob("*.md")}
        for seed in ("1", "2", "3"):
            for path, content in edited.items():
                path.write_bytes(content)
            with patch.dict(os.environ, PYTHONHASHSEED=seed):
                result = run_fusitask(self.repo, "--compare")
            yield result

    def test_several_task_rows_edited_in_one_sprint_card_are_applied_in_row_order(self):
        numbers = (3, 1, 5, 2, 4)
        rows = "".join(f"- TASK-FOO-{number:04} Assignee:[]\n" for number in numbers)
        cards = self.write_committed_cards({
            "all_users/Ana_Silva.md": "# Ana Silva\n",
            "all_sprints/SPRINT-FOO-0001.md": self.RUNNING_SPRINT.format(title="First", todo=rows),
            "all_sprints/SPRINT-FOO-0002.md": self.RUNNING_SPRINT.format(
                title="Second", todo="".join(sorted(rows.splitlines(keepends=True)))),
            **{f"all_tasks/TASK-FOO-{number:04}.md": f"# Task {number}\n## Sprints\n### Active\n- SPRINT-FOO-0001\n- SPRINT-FOO-0002\n"
               for number in numbers},
        })
        first, second = cards["all_sprints/SPRINT-FOO-0001.md"], cards["all_sprints/SPRINT-FOO-0002.md"]
        profile = cards["all_users/Ana_Silva.md"]
        committed = first.read_text(encoding="utf-8")
        row = "- [TASK-FOO-{0:04}](../all_tasks/TASK-FOO-{0:04}.md) Task {0}"
        assigned = "## Tasks\n" + "".join(f"{row.format(number)}\n" for number in numbers)
        done = "### DONE\n" + "".join(f"{row.format(number)} Assignee:[]\n" for number in numbers)

        first.write_text(committed.replace("Assignee:[]", "Assignee:[Ana_Silva]"), encoding="utf-8")
        for result in self.compare_in_processes():
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(profile.read_text(encoding="utf-8").endswith(assigned), profile.read_text(encoding="utf-8"))

        self.git("checkout", "--", ".")
        moved = done.removeprefix("### DONE\n")
        first.write_text(committed.replace(moved, "").replace("### DONE\n", done), encoding="utf-8")
        for result in self.compare_in_processes():
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(second.read_text(encoding="utf-8").endswith(done), second.read_text(encoding="utf-8"))

    def test_the_first_of_several_invalid_rows_in_a_section_is_reported(self):
        cards = self.write_committed_cards({
            "all_epics/EPIC-FOO-0001.md": "# Epic\n",
            "all_tasks/TASK-FOO-0001.md": "# Task\n## Depends on\n- blocks TASK-FOO-0002\n",
            # The committed link has no reciprocal row, so changing its role is an error.
            "all_tasks/TASK-FOO-0002.md": "# One-sided\n",
            "all_tasks/TASK-FOO-0003.md": "# Third\n",
            "all_sprints/SPRINT-FOO-0001.md": self.RUNNING_SPRINT.format(title="Sprint", todo=""),
        })
        epic, task, sprint = (cards[name] for name in ("all_epics/EPIC-FOO-0001.md", "all_tasks/TASK-FOO-0001.md",
                                                       "all_sprints/SPRINT-FOO-0001.md"))
        blocks = "- blocks [TASK-FOO-0002](TASK-FOO-0002.md) One-sided\n"
        both = "- TASK-FOO-0003 Assignee:[]\n- TASK-FOO-0002 Assignee:[]\n"
        for path, old, new, reported in (
            (epic, "## Tasks\n", "## Tasks\n- TASK-FOO-0009\n- TASK-FOO-0007\n- TASK-FOO-0008\n", "- TASK-FOO-0009"),
            (epic, "## Linked epics\n", "## Linked epics\n- EPIC-FOO-0009\n- EPIC-FOO-0007\n- EPIC-FOO-0008\n", "- EPIC-FOO-0009"),
            (task, "## Epics\n", "## Epics\n- EPIC-FOO-0009\n- EPIC-FOO-0007\n- EPIC-FOO-0008\n", "- EPIC-FOO-0009"),
            (task, "### Active\n", "### Active\n- SPRINT-FOO-0009\n- SPRINT-FOO-0007\n- SPRINT-FOO-0008\n", "- SPRINT-FOO-0009"),
            # A new row above a changed one is the first.
            (task, blocks, "- blocks TASK-FOO-0009\n- blocks TASK-FOO-0008\n" + blocks.replace("blocks", "relates to"),
             "- blocks TASK-FOO-0009"),
            (sprint, "### TODO\n", "### TODO\n" + "".join(f"- TASK-FOO-{number:04} Assignee:[]\n" for number in (9, 7, 8)),
             "- TASK-FOO-0009 Assignee:[]"),
            (sprint, "### TODO\n### IN_PROGRESS\n", f"### TODO\n{both}### IN_PROGRESS\n{both}", "- TASK-FOO-0003 Assignee:[]"),
        ):
            committed = path.read_text(encoding="utf-8")
            self.assertEqual(committed.count(old), 1)
            path.write_text(committed.replace(old, new), encoding="utf-8", newline="\n")
            with self.subTest(card=path.name, section=old):
                for result in self.compare_in_processes():
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(f"\n{reported}\nmismatches the pattern: ", result.stderr)
            path.write_text(committed, encoding="utf-8")

    def test_sprint_assignee_edit_conflicts_with_a_different_task_edit(self):
        task = "all_tasks/TASK-FOO-0001.md"
        sprint = "all_sprints/SPRINT-FOO-0001.md"
        task_text = "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | Ana_Silva |\n"
        sprint_text = "# Sprint\n## Tasks\n### TODO\n- TASK-FOO-0001 Assignee:[Ana_Silva]\n"
        self.write(task, task_text)
        self.write(sprint, sprint_text)
        self.commit()
        self.write(task, task_text.replace("Ana_Silva", "Ben_Silva"))
        sprint_path = self.write(sprint, sprint_text.replace("Ana_Silva", "Cara_Silva"))

        with self.assertRaisesRegex(ParseError, "an assignee change agreeing with task TASK-FOO-0001") as caught:
            compare_card_items(*index_card_items(read_card_pairs(self.tracker)))
        self.assertIn(str(sprint_path), str(caught.exception))

    # Each committed card type with its ID, the fields it needs besides the ID, and another card's ID.
    ID_CARDS = (
        ("all_tasks/TASK-FOO-0001.md", "TASK-FOO-0001", "", "TASK-FOO-0002"),
        ("all_epics/EPIC-FOO-0001.md", "EPIC-FOO-0001", "", "EPIC-FOO-0002"),
        ("all_sprints/SPRINT-FOO-0001.md", "SPRINT-FOO-0001", "| FIELD_STATE | OPEN |\n", "SPRINT-FOO-0002"),
        ("projects/FOO/readme.md", "PROJECT-FOO", "| FIELD_SHORTNAME | FOO |\n", "PROJECT-BAR"),
    )

    def test_a_committed_card_gets_its_id_back_for_an_emptied_or_placeholder_row(self):
        for path, card_id, rows, _ in self.ID_CARDS:
            committed = f"| FIELD_ID | {card_id} |\n"
            self.write(path, f"# Card\n## Fields\n\n| Name | Value |\n| --- | --- |\n{committed}{rows}")
            self.commit()
            # A project ID has no number, so it has no placeholder.
            placeholder = [] if path.startswith("projects/") else [f"| FIELD_ID | {card_id[:-4]}0000 |\n"]
            for id_row in ("", "| FIELD_ID | |\n", *placeholder):
                with self.subTest(path=path, id_row=id_row):
                    file = self.write(path, f"# Card\n## Fields\n\n| Name | Value |\n| --- | --- |\n{id_row}{rows}")
                    list(sync_card_changes(self.tracker))
                    self.assertIn(f"## Fields\n\n| Name | Value |\n| --- | --- |\n{committed}", file.read_text(encoding="utf-8"))

    def test_a_committed_card_refuses_another_id_at_its_row(self):
        for path, card_id, rows, other_id in self.ID_CARDS:
            with self.subTest(path=path):
                self.write(path, f"# Card\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | {card_id} |\n{rows}")
                self.commit()
                source = f"# Card\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | {other_id} |\n{rows}"
                file = self.write(path, source)
                with self.assertRaises(ParseError) as caught:
                    list(sync_card_changes(self.tracker))
                message = str(caught.exception)
                self.assertIn(f"{file}\nline(s): 6 - 6\n| FIELD_ID | {other_id} |\n", message)
                self.assertIn(f"Set this row back to | FIELD_ID | {card_id} | or clear it: a committed card keeps "
                              "its ID. If you copied another card over this file, restore the file with git restore.",
                              message)
                self.assertEqual(file.read_text(encoding="utf-8"), source)

    def test_a_committed_card_accepts_its_own_id_without_a_historical_row(self):
        for path, card_id, rows, _ in self.ID_CARDS:
            with self.subTest(path=path):
                self.write(path, f"# Card\n## Fields\n\n| Name | Value |\n| --- | --- |\n{rows}")
                self.commit()
                # The ID in another spelling still names the card.
                file = self.write(path, f"# Card\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | {card_id.lower()} |\n{rows}")
                (identifier, _, working), = list(sync_card_changes(self.tracker))
                self.assertEqual(working.field_id.entity_id, identifier)
                self.assertIn(f"| FIELD_ID | {card_id.lower()} |\n", file.read_text(encoding="utf-8"))

    def test_new_cards_keep_their_id_rows_without_history(self):
        cards = {
            "all_epics/EPIC-FOO-0001.md": "# Epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0001 |\n",
            "all_tasks/TASK-FOO-0001.md": "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n",
            "projects/FOO/readme.md": "# Project\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | PROJECT-FOO |\n| FIELD_SHORTNAME | FOO |\n",
        }
        for path, text in cards.items():
            self.write(path, text)
        old, working = index_card_items(read_card_pairs(self.tracker))
        with self.assertLogs("fusitask.card_changes", level="INFO") as log:
            compare_card_items(old, working)
        # Three ID rows and the project's short name, then one addition per card.
        self.assertEqual(len(log.records), 7)
        self.assertEqual([card.entity.field_id.entity_id.id for card in working.values()],
                         ["EPIC-FOO-0001", "TASK-FOO-0001", "PROJECT-FOO"])
        self.assertEqual(working[create_id_from_path(Path("projects/FOO/readme.md"))].entity.field_short_name
                         .field_value.normalized, "FOO")

    def test_project_writes_its_assignee_after_the_short_name(self):
        path = "projects/FOO/readme.md"
        project = self.write(path, "# Project\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | Ana_Silva |\n| FIELD_SHORTNAME | FOO |\n")
        ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path))).write()
        self.assertIn("## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | PROJECT-FOO |\n| FIELD_SHORTNAME | FOO |\n| FIELD_ASSIGNEE | Ana_Silva |\n\n"
                      "## Description\n", project.read_text(encoding="utf-8"))

    def test_writing_a_card_twice_writes_the_same_file(self):
        for path in ("all_tasks/TASK-FOO-0001.md", "all_epics/EPIC-FOO-0001.md", "all_sprints/SPRINT-FOO-0001.md",
                     "all_users/Ana_Silva.md", "projects/FOO/readme.md", "projects/FOO/sprints/active.md"):
            with self.subTest(path=path):
                card = self.write(path, "# Card\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_SHORTNAME | FOO |\n" if "readme" in path else "# Card\n")
                entity = ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))
                entity.write()
                written = card.read_text(encoding="utf-8")
                entity.write()
                self.assertEqual(card.read_text(encoding="utf-8"), written)

    def test_custom_heading_in_a_sprint_list_is_a_parse_error_at_its_line(self):
        path = "projects/FOO/sprints/active.md"
        self.write(path, "# Active\n- SPRINT-FOO-0001\n## Notes\nText\n")
        with self.assertRaisesRegex(ParseError, r"line\(s\): 3 - 3\n## Notes\nmismatches the pattern: no heading after the title"):
            ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))

    def test_writing_a_card_keeps_its_line_endings(self):
        source = "# Task\r\n## Fields\r\n\r\n| Name | Value |\r\n| --- | --- |\r\n| FIELD_STATUS | TODO |\r\n\r\n## Description\r\nText\r\n"
        for number, text, newline in (
            (1, source, b"\r\n"),
            (2, source.replace("\r\n", "\n"), b"\n"),
            # A mixed source takes the ending of its first line.
            (3, source.replace("Text\r\n", "Text\n"), b"\r\n"),
        ):
            with self.subTest(newline=newline, number=number):
                path = f"all_tasks/TASK-FOO-{number:04}.md"
                card = self.write(path)
                card.write_bytes(text.encode("utf-8"))
                ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path))).write()
                lines = card.read_bytes().splitlines(keepends=True)
                self.assertGreater(len(lines), 10)
                self.assertEqual({line[len(line.rstrip(b"\r\n")):] for line in lines}, {newline})

    def test_project_without_a_short_name_is_a_parse_error(self):
        path = "projects/FOO/readme.md"
        project = self.write(path, "# Project\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | PROJECT-FOO |\n")
        with self.assertRaisesRegex(ParseError, "a FIELD_SHORTNAME row") as caught:
            ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))
        self.assertIn(str(project), str(caught.exception))

    def test_duplicate_field_row_is_reported_at_its_source_line(self):
        for path in ("all_tasks/TASK-FOO-0001.md", "all_users/Ana_Silva.md"):
            with self.subTest(path=path):
                self.write(path, "# Card\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_CUSTOM | first |\n| field_custom | second |\n")
                with self.assertRaisesRegex(ParseError, "one FIELD_CUSTOM row") as caught:
                    ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))
                self.assertIn("line(s): 7 - 7\n| field_custom | second |\n", str(caught.exception))

    def test_writes_keep_field_rows_the_entity_does_not_model(self):
        custom = "| FIELD_CUSTOM | kept |\n"
        for kind in ("task", "epic", "project"):
            self.declare_fields(kind, FIELD_CUSTOM={"type": "string", "required": False})
        for path, fields, modeled in (
            ("all_tasks/TASK-FOO-0001.md", "", "| FIELD_STATUS | TODO |\n"),
            ("all_epics/EPIC-FOO-0001.md", "", "| FIELD_ASSIGNEE | |\n"),
            ("all_sprints/SPRINT-FOO-0001.md", "", "| FIELD_CLOSED_AT | |\n"),
            ("all_users/Ana_Silva.md", "", "| FIELD_ID | Ana_Silva |\n"),
            ("projects/FOO/readme.md", "| FIELD_SHORTNAME | FOO |\n", "| FIELD_ASSIGNEE | |\n"),
        ):
            with self.subTest(path=path):
                card = self.write(path, "# Card\n## Fields\n\n| Name | Value |\n| --- | --- |\n" + custom + fields)
                ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path))).write()
                self.assertIn(modeled + custom + "\n## ", card.read_text(encoding="utf-8"))

    def test_fenced_headings_are_content_of_their_section(self):
        path = "all_tasks/TASK-FOO-0001.md"
        prose = "# Task\nIntro\n```text\n## Example\n```\n"
        description = (
            "## Description\n~~~~markdown\n## Depends on\n- blocks TASK-FOO-0002\n```\n~~~\n~~~~\n"
            "``` not a fence ```\n### Kept heading\n"
        )
        task = self.write(path, prose + "## Fields\n\n| Name | Value |\n| --- | --- |\n" + description + "## Depends on\n")
        entity = ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))
        self.assertEqual(entity.depends_on, [])
        entity.write()
        text = task.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(prose + "## Fields\n\n| Name | Value |\n| --- | --- |\n"))
        self.assertIn(description + "## Epics\n## Depends on\n## Sprints\n", text)

    def test_epic_assignee_changes_reconcile_working_user_lists(self):
        epic = "all_epics/EPIC-FOO-0001.md"
        ana = "all_users/Ana_Silva.md"
        ben = "all_users/Ben_Silva.md"
        header = "# Epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0001 |\n"
        ana_links = "## Epics\n- EPIC-FOO-0001\n- EPIC-FOO-0002\n"
        ben_links = "## Epics\n- EPIC-FOO-0003\n"
        self.write(epic, header + "| FIELD_ASSIGNEE | Ana_Silva |\n")
        self.write(ana, "# Ana\n" + ana_links)
        self.write(ben, "# Ben\n" + ben_links)
        self.commit()
        # Also compare the profiles as roots to verify that reconciliation uses the same working entities.
        ana_file = self.write(ana, "# Ana Silva\n" + ana_links)
        ben_file = self.write(ben, "# Ben Silva\n" + ben_links)
        for value in ("Ben_Silva", "", None):
            with self.subTest(value=value):
                source = header + (f"| FIELD_ASSIGNEE | {value} |\n" if value is not None else "")
                epic_file = self.write(epic, source)
                old, working = index_card_items(read_card_pairs(self.tracker))
                epic_card, ana_card, ben_card = working.values()
                with self.assertLogs("fusitask.card_changes", level="INFO") as log:
                    compare_card_items(old, working)
                    compare_card_items(old, working)
                # Each comparison logs the assignee change and both profile title changes.
                self.assertEqual(len(log.records), 6)
                self.assertEqual([link.label.id for link in ana_card.entity.epics], ["EPIC-FOO-0002"])
                expected = ["EPIC-FOO-0003", "EPIC-FOO-0001"] if value else ["EPIC-FOO-0003"]
                self.assertEqual([link.label.id for link in ben_card.entity.epics], expected)
                self.assertEqual(epic_card.entity.field_assignee.field_value.normalized, value or "")
                self.assertEqual(epic_file.read_text(encoding="utf-8"), source)
                self.assertEqual(ana_file.read_text(encoding="utf-8"), "# Ana Silva\n" + ana_links)
                self.assertEqual(ben_file.read_text(encoding="utf-8"), "# Ben Silva\n" + ben_links)

    def test_epic_assignee_change_requires_the_new_profile_before_removing_the_old_link(self):
        epic = "all_epics/EPIC-FOO-0001.md"
        ana = "all_users/Ana_Silva.md"
        header = "# Epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0001 |\n"
        self.write(epic, header + "| FIELD_ASSIGNEE | Ana_Silva |\n")
        self.write(ana, "# Ana\n## Epics\n- EPIC-FOO-0001\n")
        self.commit()
        self.write(ana, "# Ana Silva\n## Epics\n- EPIC-FOO-0001\n")
        source = self.write(epic, header + "| FIELD_ASSIGNEE | Missing_User |\n")
        old, working = index_card_items(read_card_pairs(self.tracker))
        with self.assertRaisesRegex(ParseError, "an existing user profile all_users/Missing_User.md") as caught:
            compare_card_items(old, working)
        self.assertIn(str(source), str(caught.exception))
        self.assertEqual([link.label.id for link in working[create_id_from_path(Path(ana))].entity.epics],
                         ["EPIC-FOO-0001"])

    def test_epic_task_membership_changes_sync_task_backlinks(self):
        epic_path = "all_epics/EPIC-FOO-0001.md"
        epic_link = "- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)\n"
        other_epic = "- [EPIC-FOO-0002](../all_epics/EPIC-FOO-0002.md)\n"
        removed = self.write("all_tasks/TASK-FOO-0001.md", "# Removed task\n## Epics\n" + epic_link + other_epic)
        added = self.write("all_tasks/TASK-FOO-0002.md", "# Added task\n")
        kept = self.write("all_tasks/TASK-FOO-0003.md", "# Retained task\n## Epics\n" + epic_link)
        kept_source = kept.read_text(encoding="utf-8")
        self.write(epic_path, "# Epic\n## Tasks\n- TASK-FOO-0001\n- TASK-FOO-0003\n")
        self.commit()
        self.write(
            epic_path,
            "# Epic\n## Tasks\n"
            "- [TASK-FOO-0003](../all_tasks/TASK-FOO-0003.md) Edited title\n- TASK-FOO-0002\n",
        )

        old, working = index_card_items(read_card_pairs(self.tracker))
        (card,) = working.values()
        # A title edit still reaches the observer. Only the added and removed tasks need loading.
        with patch.object(card.entity.store, "get_object", wraps=card.entity.store.get_object) as load:
            compare_card_items(old, working)
            compare_card_items(old, working)
        changed_ids = [create_id_from_path(path.relative_to(self.tracker)) for path in (removed, added)]
        self.assertCountEqual([call.args[0] for call in load.call_args_list], changed_ids * 2)

        for task_id in changed_ids:
            card.entity.store.get_object(task_id).write()
        self.assertIn("## Epics\n" + other_epic, removed.read_text(encoding="utf-8"))
        self.assertNotIn(epic_link, removed.read_text(encoding="utf-8"))
        self.assertEqual(added.read_text(encoding="utf-8").count(epic_link), 1)
        self.assertEqual(kept.read_text(encoding="utf-8"), kept_source)

    def test_task_epic_membership_changes_sync_epic_task_lists(self):
        task_path = "all_tasks/TASK-FOO-0001.md"
        task_text = "# Task\n## Epics\n"
        member = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task\n"
        other = "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Other task\n"
        self.write(task_path, task_text + "- EPIC-FOO-0001\n- EPIC-FOO-0003\n")
        self.write("all_tasks/TASK-FOO-0002.md", "# Other task\n")
        removed = self.write("all_epics/EPIC-FOO-0001.md", "# Removed epic\n## Tasks\n" + member + other)
        added = self.write("all_epics/EPIC-FOO-0002.md", "# Added epic\n## Tasks\n" + other)
        retained = self.write("all_epics/EPIC-FOO-0003.md", "# Retained epic\n## Tasks\n" + member)
        self.commit()
        self.write(task_path, task_text + "- [EPIC-FOO-0003](../all_epics/EPIC-FOO-0003.md)\n- EPIC-FOO-0002\n")

        old, working = index_card_items(read_card_pairs(self.tracker))
        (card,) = working.values()
        store = card.entity.store
        with patch.object(store, "get_object", wraps=store.get_object) as load:
            compare_card_items(old, working)
            compare_card_items(old, working)
        retained_id = create_id_from_path(retained.relative_to(self.tracker))
        self.assertNotIn(retained_id, [call.args[0] for call in load.call_args_list])

        for path in (removed, added):
            store.get_object(create_id_from_path(path.relative_to(self.tracker))).write()
        self.assertIn("## Tasks\n" + other, removed.read_text(encoding="utf-8"))
        self.assertNotIn(member, removed.read_text(encoding="utf-8"))
        self.assertIn("## Tasks\n" + other + member, added.read_text(encoding="utf-8"))
        self.assertEqual(added.read_text(encoding="utf-8").count(member), 1)

    def test_linked_epics_report_changes_and_sync_reciprocal_rows(self):
        path = "all_epics/EPIC-FOO-0001.md"
        header = "# Epic\n## Linked epics\n"
        related = "- relates to [EPIC-FOO-0004](EPIC-FOO-0004.md) Old title\n"
        original = "- EPIC-FOO-0002\n- prerequisite EPIC-FOO-0003\n" + related
        self.write(path, header + original)
        removed = self.write("all_epics/EPIC-FOO-0002.md",
                             "# Removed child\n## Linked epics\n- has parent EPIC-FOO-0001\n")
        role_changed = self.write("all_epics/EPIC-FOO-0003.md",
                                  "# Role change\n## Linked epics\n- blocks EPIC-FOO-0001\n")
        self.write("all_epics/EPIC-FOO-0004.md", "# Retained epic\n## Linked epics\n- relates to EPIC-FOO-0001\n")
        added = self.write("all_epics/EPIC-FOO-0005.md", "# Added child\n")
        self.commit()
        changed = "- EPIC-FOO-0005\n- blocks EPIC-FOO-0003\n" + related.replace("Old title", "New title")
        self.write(path, header + changed)
        old, working = index_card_items(read_card_pairs(self.tracker))
        with self.assertLogs("fusitask.card_changes", level="INFO") as log:
            compare_card_items(old, working)
        self.assertIn(
            "epic_links_changed entity=EPIC-FOO-0001 removed=[('EPIC-FOO-0002', 'child'), "
            "('EPIC-FOO-0003', 'is blocked by')] added=[('EPIC-FOO-0003', 'blocks'), ('EPIC-FOO-0005', 'child')]",
            [record.getMessage() for record in log.records],
        )
        (card,) = working.values()
        compare_card_items(old, working)
        for target in (removed, role_changed, added):
            target_id = create_id_from_path(target.relative_to(self.tracker))
            card.entity.store.get_object(target_id).write()
        self.assertNotIn("EPIC-FOO-0001", removed.read_text(encoding="utf-8"))
        self.assertIn("- is blocked by [EPIC-FOO-0001](EPIC-FOO-0001.md) Epic\n",
                      role_changed.read_text(encoding="utf-8"))
        self.assertEqual(added.read_text(encoding="utf-8").count(
            "- has parent [EPIC-FOO-0001](EPIC-FOO-0001.md) Epic\n"), 1)
        self.commit()

        self.write(path, header + changed.replace("New title", "Edited title"))
        with self.assertLogs("fusitask.card_changes", level="INFO") as log:
            compare_card_items(*index_card_items(read_card_pairs(self.tracker)))
        self.assertEqual(len(log.records), 1)
        self.assertTrue(log.records[0].getMessage().startswith("on_links_changed "))

    def test_linked_epics_leave_an_existing_reciprocal_row_in_place(self):
        source = "all_epics/EPIC-FOO-0001.md"
        target = self.write(
            "all_epics/EPIC-FOO-0002.md",
            "# Target\n## Linked epics\n- has parent [EPIC-FOO-0001](EPIC-FOO-0001.md) Parent\n",
        )
        self.write(source, "# Parent\n")
        self.commit()
        self.write(source, "# Parent\n## Linked epics\n- EPIC-FOO-0002\n")
        old, working = index_card_items(read_card_pairs(self.tracker))
        compare_card_items(old, working)

        (card,) = working.values()
        peer = card.entity.store.get_object(create_id_from_path(target.relative_to(self.tracker)))
        (link,) = peer.linked_epics
        self.assertIs(link, peer.document.epic_section.parsed_links[0])

    def test_linked_epics_compare_edits_and_deletions_on_both_cards(self):
        first = "all_epics/EPIC-FOO-0001.md"
        second = "all_epics/EPIC-FOO-0002.md"
        header = "# Epic\n## Linked epics\n"
        self.write(first, header + "- blocks EPIC-FOO-0002\n")
        self.write(second, header + "- is blocked by EPIC-FOO-0001\n")
        self.commit()

        edited_first = "- clones EPIC-FOO-0002\n"
        edited_second = "- is cloned by EPIC-FOO-0001\n"
        for first_row, second_row, error in (
            # Matching edits on both cards are also what a second comparison finds after the first one writes.
            (edited_first, edited_second, None),
            (edited_first, "- duplicates EPIC-FOO-0001\n", "a change on only one side of the epic link"),
            ("", edited_second, "a change on only one side of the epic link"),
            (edited_first, "", "an existing reciprocal epic link in EPIC-FOO-0002"),
            ("", "", None),
        ):
            with self.subTest(first_row=first_row, second_row=second_row):
                self.write(first, header + first_row)
                self.write(second, header + second_row)
                old, working = index_card_items(read_card_pairs(self.tracker))
                if error is None:
                    compare_card_items(old, working)
                    rows = [[link.original.get_text() for link in card.entity.linked_epics] for card in working.values()]
                    self.assertEqual(rows, [[row] if row else [] for row in (first_row, second_row)])
                else:
                    with self.assertRaisesRegex(ParseError, error):
                        compare_card_items(old, working)

    def test_task_relationships_sync_reciprocal_roles_on_write(self):
        source = "all_tasks/TASK-FOO-0001.md"
        header = "# Source task\n## Depends on\n"
        reciprocal = "[TASK-FOO-0001](TASK-FOO-0001.md) Source task\n"
        keep = "- relates to [TASK-FOO-0005](TASK-FOO-0005.md) Retained task\n"
        other = "- duplicates [TASK-FOO-0006](TASK-FOO-0006.md) Unrelated task\n"
        self.write(source, header + "- blocks TASK-FOO-0002\n- clones TASK-FOO-0003\n" + keep)
        removed = self.write("all_tasks/TASK-FOO-0002.md", "# Removed task\n## Depends on\n- is blocked by " + reciprocal)
        changed = self.write("all_tasks/TASK-FOO-0003.md", "# Changed task\n## Depends on\n- is cloned by " + reciprocal)
        added = self.write("all_tasks/TASK-FOO-0004.md", "# Added task\n## Depends on\n" + other)
        self.write("all_tasks/TASK-FOO-0005.md", "# Retained task\n## Depends on\n- relates to " + reciprocal)
        self.write("all_tasks/TASK-FOO-0006.md", "# Unrelated task\n")
        self.commit()
        self.write(source, header + "- is duplicated by TASK-FOO-0003\n- is blocked by TASK-FOO-0004\n"
                   + keep.replace("Retained task", "Edited title"))

        old, working = index_card_items(read_card_pairs(self.tracker))
        compare_card_items(old, working)
        compare_card_items(old, working)
        (card,) = working.values()
        for path in (removed, changed, added):
            task_id = create_id_from_path(path.relative_to(self.tracker))
            card.entity.store.get_object(task_id).write()

        self.assertNotIn(reciprocal, removed.read_text(encoding="utf-8"))
        self.assertIn("## Depends on\n- duplicates " + reciprocal, changed.read_text(encoding="utf-8"))
        added_text = added.read_text(encoding="utf-8")
        self.assertIn("## Depends on\n" + other + "- blocks " + reciprocal, added_text)
        self.assertEqual(added_text.count(reciprocal), 1)

    def test_task_relationships_compare_edits_and_deletions_on_both_cards(self):
        first = "all_tasks/TASK-FOO-0001.md"
        second = "all_tasks/TASK-FOO-0002.md"
        header = "# Task\n## Depends on\n"
        self.write(first, header + "- blocks TASK-FOO-0002\n")
        self.write(second, header + "- is blocked by TASK-FOO-0001\n")
        self.commit()

        edited_first = "- clones TASK-FOO-0002\n"
        edited_second = "- is cloned by TASK-FOO-0001\n"
        for first_row, second_row, error in (
            # Matching edits on both cards are also what a second comparison finds after the first one writes.
            (edited_first, edited_second, None),
            (edited_first, "- duplicates TASK-FOO-0001\n", "a change on only one side of the task link"),
            ("", edited_second, "a change on only one side of the task link"),
            (edited_first, "", "an existing reciprocal task link in TASK-FOO-0002"),
            ("", "", None),
        ):
            with self.subTest(first_row=first_row, second_row=second_row):
                self.write(first, header + first_row)
                self.write(second, header + second_row)
                old, working = index_card_items(read_card_pairs(self.tracker))
                if error is None:
                    compare_card_items(old, working)
                    rows = [[link.original.get_text() for link in card.entity.depends_on] for card in working.values()]
                    self.assertEqual(rows, [[row] if row else [] for row in (first_row, second_row)])
                else:
                    with self.assertRaisesRegex(ParseError, error):
                        compare_card_items(old, working)

    def test_sprint_list_removal_keeps_state_and_addition_checks_other_lists(self):
        active = "projects/FOO/sprints/active.md"
        backlog = "projects/FOO/sprints/backlog.md"
        sprint_path = "all_sprints/SPRINT-FOO-0001.md"
        row = "- SPRINT-FOO-0001\n"
        self.write(sprint_path, "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n")
        self.write(active, "# Active\n" + row)
        self.write(backlog, "# Backlog\n")
        self.commit()

        self.write(active, "# Active\n")
        old, working = index_card_items(read_card_pairs(self.tracker))
        compare_card_items(old, working)
        (card,) = working.values()
        sprint = card.entity.store.get_object(create_id_from_path(Path(sprint_path)))
        self.assertEqual(sprint.field_state.state.normalized, "RUNNING")

        self.write(active, "# Active\n" + row)
        source = self.write(backlog, "# Backlog\n" + row)
        with self.assertRaisesRegex(ParseError, "already in active.md") as caught:
            compare_card_items(*index_card_items(read_card_pairs(self.tracker)))
        self.assertIn(str(source), str(caught.exception))

    def test_sprint_list_transitions_update_schedule_and_task_backlink(self):
        task_path = "all_tasks/TASK-FOO-0001.md"
        sprint_path = "all_sprints/SPRINT-FOO-0001.md"
        row = "- SPRINT-FOO-0001\n"
        self.write(task_path, "# Task\n## Sprints\n### Backlog\n" + row)
        self.write(sprint_path, "# Sprint\n## Tasks\n### TODO\n- TASK-FOO-0001 Assignee:[]\n")
        for name in ("active", "backlog", "completed"):
            self.write(f"projects/FOO/sprints/{name}.md", f"# {name.title()}\n" + (row if name == "backlog" else ""))
        self.commit()

        source = "backlog"
        for destination, state, day, end, duration, closed_at in (
            ("active", "RUNNING", 2, "2026-11-16T09:00:00Z", "P14D", ""),
            ("backlog", "OPEN", 4, "2026-11-16T09:00:00Z", "P14D", ""),
            ("active", "RUNNING", 6, "2026-11-16T09:00:00Z", "P14D", ""),
            ("completed", "CLOSED", 11, "2026-11-11T09:00:00Z", "P9D", "2026-11-11T09:00:00Z"),
            ("active", "RUNNING", 13, "2026-11-11T09:00:00Z", "P9D", ""),
        ):
            with self.subTest(source=source, destination=destination):
                self.write(f"projects/FOO/sprints/{source}.md", f"# {source.title()}\n")
                path = f"projects/FOO/sprints/{destination}.md"
                self.write(path, f"# {destination.title()}\n" + row)
                sprint = self.assert_sprint_transition(
                    path, sprint_path, datetime(2026, 11, day, 9, tzinfo=timezone.utc),
                    state, "2026-11-02T09:00:00Z", end, duration, closed_at,
                )
                task = sprint.store.get_object(create_id_from_path(Path(task_path)))
                task.write()
                task_text = (self.tracker / task_path).read_text(encoding="utf-8")
                backlink = f"- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Sprint [{state}]"
                self.assertIn(f"### {destination.title()}\n{backlink}\n", task_text)
                self.assertEqual(task_text.count("SPRINT-FOO-0001]"), 1)
                self.commit()
                source = destination

    def test_sprint_list_activation_derives_duration_from_an_explicit_end(self):
        path = "projects/FOO/sprints/active.md"
        sprint_path = "all_sprints/SPRINT-FOO-0001.md"
        self.write(path, "# Active\n")
        self.write(sprint_path, "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_END_TIME | 2026-11-05T09:00:00Z |\n")
        self.commit()
        self.write(path, "# Active\n- SPRINT-FOO-0001\n")

        self.assert_sprint_transition(path, sprint_path, datetime(2026, 11, 2, 9, tzinfo=timezone.utc),
                                      "RUNNING", "2026-11-02T09:00:00Z", "2026-11-05T09:00:00Z", "P3D", "")

    def test_sprint_list_closure_sets_zero_duration_for_missing_or_future_start(self):
        path = "projects/FOO/sprints/completed.md"
        self.write(path, "# Completed\n")
        for number, start in ((1, ""), (2, "2026-11-20T09:00:00Z")):
            self.write(f"all_sprints/SPRINT-FOO-{number:04}.md", f"# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_START_TIME | {start} |\n")
        self.commit()
        self.write(path, "# Completed\n- SPRINT-FOO-0001\n- SPRINT-FOO-0002\n")

        now = datetime(2026, 11, 11, 9, tzinfo=timezone.utc)
        stamp = "2026-11-11T09:00:00Z"
        for number in (1, 2):
            with self.subTest(number=number):
                self.assert_sprint_transition(path, f"all_sprints/SPRINT-FOO-{number:04}.md", now,
                                              "CLOSED", stamp, stamp, "PT0S", stamp)

        self.commit()
        self.write(path, "# Completed\n- SPRINT-FOO-0002\n")
        active = "projects/FOO/sprints/active.md"
        self.write(active, "# Active\n- SPRINT-FOO-0001\n")
        self.assert_sprint_transition(active, "all_sprints/SPRINT-FOO-0001.md", now,
                                      "RUNNING", stamp, "2026-11-25T09:00:00Z", "P14D", "")

    def assert_sprint_transition(self, list_path, sprint_path, now, state, start, end, duration, closed_at):
        old, working = index_card_items(read_card_pairs(self.tracker))
        card = working[create_id_from_path(Path(list_path))]
        card.entity.store.reference_time = now
        compare_card_items(old, working)
        sprint = card.entity.store.get_object(create_id_from_path(Path(sprint_path)))
        sprint.write()
        saved = (self.tracker / sprint_path).read_text(encoding="utf-8")
        for name, value in (("FIELD_STATE", state), ("FIELD_START_TIME", start), ("FIELD_END_TIME", end),
                            ("FIELD_DURATION", duration), ("FIELD_CLOSED_AT", closed_at)):
            self.assertIn(field_row(name, value) + "\n", saved)
        return sprint

    def test_sprint_updates_task_links_using_one_section_at_a_time(self):
        sprint_path = "all_sprints/SPRINT-FOO-0001.md"
        header = "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n\n## Tasks\n"
        backlink = "## Sprints\n### Active\n- SPRINT-FOO-0001\n"
        removed = self.write(
            "all_tasks/TASK-FOO-0001.md", "# Removed task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | IN_PROGRESS |\n" + backlink,
        )
        added = self.write("all_tasks/TASK-FOO-0002.md", "# Added task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n")
        moved = self.write(
            "all_tasks/TASK-FOO-0003.md", "# Moved task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | DONE |\n" + backlink,
        )
        self.write(sprint_path, header + "### TODO\n### IN_PROGRESS\n- TASK-FOO-0001 Assignee:[]\n"
                   "### DONE\n- TASK-FOO-0003 Assignee:[]\n")
        self.commit()
        self.write(sprint_path, header + "### TODO\n- TASK-FOO-0003 Assignee:[]\n"
                   "### IN_PROGRESS\n- TASK-FOO-0002 Assignee:[]\n- TASK-FOO-0002 Assignee:[]\n### DONE\n")

        old, working = index_card_items(read_card_pairs(self.tracker))
        (sprint_id, card), = working.items()
        sprint = card.entity
        sync_links(sprint, old[sprint_id]["Tasks/DONE"]["links"], [], "Tasks/DONE")
        moved_id = create_id_from_path(moved.relative_to(self.tracker))
        moved_task = sprint.store.get_object(moved_id)
        self.assertEqual(moved_task.field_status.status.normalized, "TODO")
        self.assertEqual([link.label for link in moved_task.active_sprints], [sprint_id])

        compare_card_items(old, working)
        sprint_link = "- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Sprint [RUNNING]"
        for path, status, link_count in ((removed, "IN_PROGRESS", 0), (moved, "TODO", 1), (added, "IN_PROGRESS", 1)):
            with self.subTest(task=path.name):
                task_id = create_id_from_path(path.relative_to(self.tracker))
                card.entity.store.get_object(task_id).write()
                text = path.read_text(encoding="utf-8")
                self.assertIn(f"| FIELD_STATUS | {status} |", text)
                self.assertEqual(text.count(sprint_link), link_count)

    def test_sprint_rejects_adding_a_task_still_in_another_group(self):
        sprint_path = "all_sprints/SPRINT-FOO-0001.md"
        row = "- TASK-FOO-0001 Assignee:[]\n"
        source = "# Sprint\n## Tasks\n### TODO\n" + row + "### IN_PROGRESS\n"
        self.write(sprint_path, source)
        self.write("all_tasks/TASK-FOO-0001.md", "# Task\n")
        self.commit()
        sprint = self.write(sprint_path, source + row)

        old, working = index_card_items(read_card_pairs(self.tracker))
        with self.assertRaisesRegex(ParseError, "already in TODO") as caught:
            compare_card_items(old, working)
        self.assertIn(str(sprint), str(caught.exception))

    def test_compare_reports_whole_link_section_for_row_edits_reorder_and_deletion(self):
        path = "all_sprints/SPRINT-FOO-0001.md"
        header = "# Sprint\n## Tasks\n### TODO\n"
        a = "- [TASK-FOO-0001](a.md) First Assignee:[]\n"
        b = "- TASK-FOO-0002 Assignee:[]\n"
        c = "- TASK-FOO-0003 Assignee:[]\n"
        original = [a, b, c]
        self.write(path, header + "".join(original))
        self.write("all_tasks/TASK-FOO-0001.md", "# Retained task\n")
        self.write("all_tasks/TASK-FOO-0002.md", "# Removed task\n")
        self.write("all_users/Ana_Silva.md", "# Ana Silva\n")
        self.commit()
        for rows in ([a, c], [c, b, a], [a.replace("First", "Edited"), b, c],
                     [a.replace("a.md", "./a.md"), b, c], [a.replace("- ", "* "), b, c],
                     [a.replace("[]", "[Ana_Silva]"), b, c]):
            with self.subTest(rows=rows):
                self.write(path, header + "".join(rows))
                old, working = index_card_items(read_card_pairs(self.tracker))
                if rows == [a, c]:
                    identifier = create_id_from_path(Path(path))
                    self.assertFalse(any(link.has_changes() for link in working[identifier]["Tasks/TODO"]["links"]))
                    self.assertEqual(old[identifier]["Tasks/TODO"]["links"][1].original.get_lines(0, -1), [(5, b)])
                with self.assertLogs("fusitask.card_changes", level="INFO") as log:
                    compare_card_items(old, working)
                self.assertEqual([r.getMessage() for r in log.records], [
                    f"on_links_changed entity=SPRINT-FOO-0001 section='Tasks/TODO' old={original!r} new={rows!r}"
                ])

    def test_compare_ignores_line_numbers_and_field_spelling(self):
        task = "all_tasks/TASK-FOO-0001.md"
        source = "# A\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n\n## Sprints\n### Active\n- SPRINT-FOO-0001\n"
        self.write(task, source)
        self.commit()
        self.write(task, source.replace("# A\n", "# A\n\n").replace("FIELD_ASSIGNEE", "field_assignee"))
        with self.assertNoLogs("fusitask.card_changes", level="INFO"):
            compare_card_items(*index_card_items(read_card_pairs(self.tracker)))

    def test_a_checkout_that_converts_line_endings_changes_no_link(self):
        # As on Windows by default, the checkout of HEAD gets other line endings than the working files.
        self.git("config", "core.autocrlf", "true")
        path = "all_tasks/TASK-FOO-0001.md"
        # A row whose target is missing is reported when it changed.
        source = "# Task\n## Depends on\n- is blocked by [TASK-FOO-0002](TASK-FOO-0002.md) Gone\n"
        self.write(path, source)
        self.write("all_tasks/TASK-FOO-0003.md", "# Third\n")
        self.commit()
        for edited in (source.replace("# Task\n", "# Task\nEdited.\n"), source + "- is blocked by TASK-FOO-0003\n"):
            with self.subTest(edited=edited):
                self.write(path, edited)
                list(sync_card_changes(self.tracker))

    def test_compare_reports_an_added_empty_link_section(self):
        task = "all_tasks/TASK-FOO-0001.md"
        self.write(task, "# A\n## Sprints\n### Active\n")
        self.commit()
        self.write(task, "# A\n## Sprints\n### Active\n### Backlog\n")
        old, working = index_card_items(read_card_pairs(self.tracker))
        (card,) = working.values()
        with patch.object(card.entity, "on_links_changed", wraps=card.entity.on_links_changed) as handler:
            with self.assertLogs("fusitask.card_changes", level="INFO") as log:
                compare_card_items(old, working)
        handler.assert_called_once_with(None, [], "Sprints/Backlog")
        self.assertEqual([r.getMessage() for r in log.records], [
            "on_links_changed entity=TASK-FOO-0001 section='Sprints/Backlog' old=None new=[]",
        ])

    def test_observer_receives_source_objects_in_order_with_their_working_owner(self):
        task = "all_tasks/TASK-FOO-0001.md"
        self.write(task, "# A\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | Ana_Silva |\n\n"
                         "## Sprints\n### Active\n- SPRINT-FOO-0001\n")
        self.commit()
        self.write(task, "# A\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n\n## Sprints\n### Active\n")
        pairs = list(read_card_pairs(self.tracker))
        (identifier, _, entity), = pairs
        old, working = index_card_items(pairs)
        observer = Mock(spec=CardChangeObserver)
        with self.assertNoLogs("fusitask.card_changes", level="INFO"):
            compare_card_items(old, working, observer)

        expected = [
            ("on_field_changed", old[identifier]["Fields"]["FIELD_ASSIGNEE"], None, "Fields"),
            ("on_field_changed", None, working[identifier]["Fields"]["FIELD_STATUS"], "Fields"),
            ("on_links_changed", old[identifier]["Sprints/Active"]["links"],
             working[identifier]["Sprints/Active"]["links"], "Sprints/Active"),
        ]
        self.assertEqual(len(observer.method_calls), len(expected))
        for event, (method, before, after, path) in zip(observer.method_calls, expected):
            name, (old_arg, new_arg, context), _ = event
            self.assertEqual(name, method)
            self.assertIs(old_arg, before)
            self.assertIs(new_arg, after)
            self.assertIs(context.entity, entity)
            self.assertEqual(context.section_path, path)

    def test_sync_writes_each_root_with_its_loaded_cards_before_reading_the_next(self):
        sprint = self.write("all_sprints/SPRINT-FOO-0001.md", "# Sprint\n")
        epic = self.write("all_epics/EPIC-FOO-0001.md", "# Epic\n## Tasks\n")
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Sprints\n### Backlog\n- SPRINT-FOO-0001\n")
        storage = ObjectStorage(self.tracker)
        for card in (epic, task):
            storage.get_object(create_id_from_path(card.relative_to(self.tracker))).write()
        self.commit()
        sprint_source = sprint.read_bytes()
        epic.write_text(epic.read_text(encoding="utf-8").replace("## Tasks\n", "## Tasks\n- TASK-FOO-0001\n"),
                        encoding="utf-8")
        # A prose edit makes the task a root without a change that loads other cards.
        task.write_text(task.read_text(encoding="utf-8").replace("# Task\n", "# Task\nEdited prose.\n"), encoding="utf-8")
        epic_row = "- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)\n"

        with self.assertLogs("fusitask.card_changes", level="INFO") as log:
            roots = [identifier.id for identifier, _, _ in sync_card_changes(self.tracker)]
        self.assertEqual(roots, ["EPIC-FOO-0001", "TASK-FOO-0001"])
        # The task root rereads the backlink that the epic root wrote.
        self.assertEqual([record.getMessage() for record in log.records], [
            "on_links_changed entity=EPIC-FOO-0001 section='Tasks' old=[] new=['- TASK-FOO-0001\\n']",
            f"on_links_changed entity=TASK-FOO-0001 section='Epics' old=[] new={[epic_row]!r}",
        ])
        self.assertIn("## Tasks\n- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task\n",
                      epic.read_text(encoding="utf-8"))
        self.assertIn("## Epics\n" + epic_row + "## Depends on\n", task.read_text(encoding="utf-8"))
        # Writing the task loads its sprint only to render the backlink title.
        self.assertEqual(sprint.read_bytes(), sprint_source)

    def test_second_sync_before_commit_succeeds_and_changes_no_file(self):
        task = self.write("all_tasks/TASK-FOO-0001.md",
                          "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n\n## Sprints\n### Active\n- SPRINT-FOO-0001\n")
        prerequisite = self.write("all_tasks/TASK-FOO-0002.md", "# Prerequisite\n")
        sprint = self.write("all_sprints/SPRINT-FOO-0001.md",
                            "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n"
                            "| FIELD_DURATION | P7D |\n\n## Tasks\n### TODO\n- TASK-FOO-0001 Assignee:[]\n")
        parent = self.write("all_epics/EPIC-FOO-0001.md", "# Parent\n")
        child = self.write("all_epics/EPIC-FOO-0002.md", "# Child\n")
        storage = ObjectStorage(self.tracker)
        for card in (task, prerequisite, sprint, parent, child):
            storage.get_object(create_id_from_path(card.relative_to(self.tracker))).write()
        self.commit()
        task.write_text(task.read_text(encoding="utf-8").replace("| TODO |", "| DONE |").replace(
            "## Depends on\n", "## Depends on\n- is blocked by TASK-FOO-0002\n"), encoding="utf-8")
        parent.write_text(parent.read_text(encoding="utf-8").replace(
            "## Linked epics\n", "## Linked epics\n- EPIC-FOO-0002\n"), encoding="utf-8")

        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertIn("### DONE\n- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task Assignee:[]\n",
                      sprint.read_text(encoding="utf-8"))
        self.assertIn("- blocks [TASK-FOO-0001](TASK-FOO-0001.md) Task\n", prerequisite.read_text(encoding="utf-8"))
        self.assertIn("- has parent [EPIC-FOO-0001](EPIC-FOO-0001.md) Parent\n", child.read_text(encoding="utf-8"))
        written = {card: card.read_bytes() for card in self.tracker.rglob("*.md")}
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            roots = [identifier.id for identifier, _, _ in sync_card_changes(self.tracker)]
        self.assertEqual(roots, ["EPIC-FOO-0001", "EPIC-FOO-0002", "SPRINT-FOO-0001", "TASK-FOO-0001", "TASK-FOO-0002"])
        self.assertEqual({card: card.read_bytes() for card in self.tracker.rglob("*.md")}, written)

    def write_committed_cards(self, cards):
        """Write the cards in their normalized form and commit them."""
        paths = {name: self.write(name, text) for name, text in cards.items()}
        storage = ObjectStorage(self.tracker)
        for path in paths.values():
            storage.get_object(create_id_from_path(path.relative_to(self.tracker))).write()
        self.commit()
        return paths

    def assert_rows_retitled(self, paths, before, rows):
        """Each card differs from its text before the sync only by its renamed row, in the same place."""
        for name, (old_row, new_row) in rows.items():
            with self.subTest(card=name):
                self.assertIn(old_row, before[name])
                self.assertEqual(paths[name].read_text(encoding="utf-8"), before[name].replace(old_row, new_row))

    def test_renaming_a_task_rewrites_the_rows_that_show_its_title_and_a_second_sync_changes_nothing(self):
        cards = self.write_committed_cards({
            "all_tasks/TASK-FOO-0001.md": "# Old title\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | Ana_Silva |\n| FIELD_STATUS | TODO |\n\n"
                                          "## Epics\n- EPIC-FOO-0001\n## Depends on\n- is blocked by TASK-FOO-0002\n"
                                          "## Sprints\n### Active\n- SPRINT-FOO-0001\n",
            "all_tasks/TASK-FOO-0002.md": "# Other\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n\n## Depends on\n- blocks TASK-FOO-0001\n"
                                          "## Sprints\n### Active\n- SPRINT-FOO-0001\n",
            "all_epics/EPIC-FOO-0001.md": "# Epic\n## Tasks\n- TASK-FOO-0002\n- TASK-FOO-0001\n",
            # The row's marker differs from the task's assignee, so a rewrite must keep the row's own marker.
            "all_sprints/SPRINT-FOO-0001.md": "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n"
                                              "| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n| FIELD_DURATION | P7D |\n\n"
                                              "## Tasks\n### TODO\n- TASK-FOO-0001 Assignee:[Bob_Lee]\n"
                                              "- TASK-FOO-0002 Assignee:[]\n",
            "all_users/Ana_Silva.md": "# Ana Silva\n## Tasks\n- TASK-FOO-0001\n",
        })
        task = cards["all_tasks/TASK-FOO-0001.md"]
        task.write_text(task.read_text(encoding="utf-8").replace("# Old title\n", "# New title\n"), encoding="utf-8")
        before = {name: path.read_text(encoding="utf-8") for name, path in cards.items()}

        with self.assertLogs("fusitask.card_changes", level="INFO") as log:
            list(sync_card_changes(self.tracker))
        self.assertEqual([record.getMessage() for record in log.records],
                         ["on_title_changed entity=TASK-FOO-0001 old='Old title' new='New title'"])
        link = "[TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md)"
        self.assert_rows_retitled(cards, before, {
            "all_tasks/TASK-FOO-0001.md": ("", ""),
            "all_tasks/TASK-FOO-0002.md": ("- blocks [TASK-FOO-0001](TASK-FOO-0001.md) Old title\n",
                                           "- blocks [TASK-FOO-0001](TASK-FOO-0001.md) New title\n"),
            "all_epics/EPIC-FOO-0001.md": (f"- {link} Old title\n", f"- {link} New title\n"),
            "all_sprints/SPRINT-FOO-0001.md": (f"- {link} Old title Assignee:[Bob_Lee]\n",
                                               f"- {link} New title Assignee:[Bob_Lee]\n"),
            "all_users/Ana_Silva.md": (f"- {link} Old title\n", f"- {link} New title\n"),
        })
        written = {path: path.read_bytes() for path in cards.values()}
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertEqual({path: path.read_bytes() for path in cards.values()}, written)

    def renamed_sprint_and_epic_cards(self):
        return self.write_committed_cards({
            "all_tasks/TASK-FOO-0001.md": "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n\n## Sprints\n### Active\n- SPRINT-FOO-0001\n",
            "all_sprints/SPRINT-FOO-0001.md": "# Old sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n"
                                              "| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n| FIELD_DURATION | P7D |\n\n"
                                              "## Tasks\n### TODO\n- TASK-FOO-0001 Assignee:[]\n",
            "projects/FOO/sprints/active.md": "# Active\n- SPRINT-FOO-0001\n",
            "all_epics/EPIC-FOO-0001.md": "# Old epic\n## Linked epics\n- relates to EPIC-FOO-0002\n",
            "all_epics/EPIC-FOO-0002.md": "# Linked\n## Linked epics\n- relates to EPIC-FOO-0001\n",
        })

    def test_renaming_a_sprint_or_an_epic_rewrites_the_rows_that_show_its_title(self):
        cards = self.renamed_sprint_and_epic_cards()
        for name, title in (("all_sprints/SPRINT-FOO-0001.md", "sprint"), ("all_epics/EPIC-FOO-0001.md", "epic")):
            path = cards[name]
            path.write_text(path.read_text(encoding="utf-8").replace(f"# Old {title}\n", f"# New {title}\n"),
                            encoding="utf-8")
        before = {name: path.read_text(encoding="utf-8") for name, path in cards.items()}

        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        sprint = "[SPRINT-FOO-0001]({}all_sprints/SPRINT-FOO-0001.md)"
        self.assert_rows_retitled(cards, before, {
            "all_tasks/TASK-FOO-0001.md": (f"- {sprint.format('../')} Old sprint [RUNNING]\n",
                                           f"- {sprint.format('../')} New sprint [RUNNING]\n"),
            "projects/FOO/sprints/active.md": (f"- {sprint.format('../../../')} Old sprint [RUNNING]\n",
                                               f"- {sprint.format('../../../')} New sprint [RUNNING]\n"),
            "all_epics/EPIC-FOO-0002.md": ("- relates to [EPIC-FOO-0001](EPIC-FOO-0001.md) Old epic\n",
                                           "- relates to [EPIC-FOO-0001](EPIC-FOO-0001.md) New epic\n"),
        })

    def test_only_a_title_change_loads_the_cards_that_show_the_title(self):
        cards = self.renamed_sprint_and_epic_cards()
        sprint = cards["all_sprints/SPRINT-FOO-0001.md"]
        committed = sprint.read_text(encoding="utf-8")
        for old, new, loaded in (
            ("| P7D |", "| P8D |", []),
            ("# Old sprint\n", "# New sprint\n", ["projects/FOO/sprints/active.md", "all_tasks/TASK-FOO-0001.md"]),
        ):
            with self.subTest(edit=new):
                sprint.write_text(committed.replace(old, new), encoding="utf-8")
                old_cards, working = index_card_items(read_card_pairs(self.tracker))
                (card,) = working.values()
                with self.assertLogs("fusitask.card_changes", level="INFO"), \
                        patch.object(card.entity.store, "get_object", wraps=card.entity.store.get_object) as load:
                    compare_card_items(old_cards, working)
                self.assertEqual([call.args[0] for call in load.call_args_list],
                                 [create_id_from_path(Path(name)) for name in loaded])

    def sync_at(self, *instants):
        """Run sync_card_changes with the reference instants that new storages take from the clock, the last repeated."""
        with patch("fusitask.model.object_storage.datetime") as clock, \
                self.assertLogs("fusitask.card_changes", level="INFO"):
            clock.now.side_effect = chain(instants, repeat(instants[-1]))
            list(sync_card_changes(self.tracker))

    def test_custom_fields_get_defaults_on_new_cards_and_are_checked_against_the_schema(self):
        fields = {
            "FIELD_SIZE": {"type": "integer", "required": False, "default": 3},
            "FIELD_DUE": {"type": "date", "required": False},
            "FIELD_LEVEL": {"type": "enum", "required": False, "values": ["LOW", "HIGH"],
                            "transitions": {"LOW": ["HIGH"], "HIGH": []}},
        }
        self.declare_fields("task", **fields)
        committed = self.write("all_tasks/TASK-FOO-0001.md", "# Committed\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_LEVEL | HIGH |\n")
        self.commit()
        new = self.write("all_tasks/TASK-FOO-0002.md", "# New\n")
        committed.write_text("# Renamed\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_LEVEL | HIGH |\n| FIELD_DUE | tomorrow |\n", encoding="utf-8", newline="\n")
        self.sync_at(datetime(2026, 11, 23, 14, 20, 5, tzinfo=timezone.utc))
        self.assertIn("| FIELD_SIZE | 3 |", new.read_text(encoding="utf-8"))
        committed_text = committed.read_text(encoding="utf-8")
        self.assertNotIn("FIELD_SIZE", committed_text)
        self.assertIn("| FIELD_DUE | 2026-11-24 |", committed_text)

        self.commit()
        committed.write_text(committed_text.replace("| HIGH |", "| LOW |"), encoding="utf-8", newline="\n")
        with self.assertRaisesRegex(ParseError, re.escape("| FIELD_LEVEL | LOW |\nmismatches the pattern: "
                                                          "a transition the workflow allows, not 'HIGH' to 'LOW'")):
            list(sync_card_changes(self.tracker))

        self.git("checkout", "--", ".")
        self.declare_fields("task", **fields, FIELD_TEAM={"type": "string", "required": True})
        diagnostics = validate_cards(self.tracker)[1]
        self.assertEqual(len(diagnostics), 2, diagnostics)
        self.assertTrue(all("a value for the required field FIELD_TEAM" in message for message in diagnostics))

    def test_sync_writes_canonical_values_for_date_and_period_forms_in_changed_rows(self):
        # A Monday, so the start "monday" is the reference date.
        reference = datetime(2026, 11, 23, 14, 20, 5, tzinfo=timezone.utc)
        sprint_fields = "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_START_TIME | %s |\n| FIELD_DURATION | %s |\n| FIELD_END_TIME | |\n"
        cards = self.write_committed_cards({"all_sprints/SPRINT-FOO-0002.md": sprint_fields % ("2026-11-02T09:00:00Z", "P14D")})
        new = self.write("all_sprints/SPRINT-FOO-0001.md", sprint_fields % ("monday", "2 weeks"))
        committed = cards["all_sprints/SPRINT-FOO-0002.md"]
        # Only the duration and end change, so the committed start stays as written.
        committed.write_text(committed.read_text(encoding="utf-8").replace("| P14D |", "| 1 week |").replace(
            "| 2026-11-16T09:00:00Z |", "| |"), encoding="utf-8")

        self.sync_at(reference)
        for card, start, duration, end in (
            (new, "2026-11-23T09:00:00Z", "P14D", "2026-12-07T09:00:00Z"),
            (committed, "2026-11-02T09:00:00Z", "P7D", "2026-11-09T09:00:00Z"),
        ):
            with self.subTest(card=card.name):
                self.assertIn(f"| FIELD_START_TIME | {start} |\n| FIELD_DURATION | {duration} |\n"
                              f"| FIELD_END_TIME | {end} |\n", card.read_text(encoding="utf-8"))
        written = {card: card.read_bytes() for card in (new, committed)}
        self.sync_at(datetime(2026, 11, 30, tzinfo=timezone.utc))
        self.assertEqual({card: card.read_bytes() for card in (new, committed)}, written)

    def test_one_sync_resolves_every_card_against_one_reference_instant(self):
        sprints = [self.write(f"all_sprints/SPRINT-FOO-000{number}.md",
                              "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_START_TIME | now |\n| FIELD_DURATION | 1d |\n")
                   for number in (1, 2)]
        first = datetime(2026, 11, 23, 14, 20, 5, tzinfo=timezone.utc)
        self.sync_at(first, datetime(2026, 11, 23, 14, 20, 6, tzinfo=timezone.utc))
        for sprint in sprints:
            self.assertIn("| FIELD_START_TIME | 2026-11-23T14:20:05Z |\n", sprint.read_text(encoding="utf-8"))

    def test_date_forms_are_reported_at_their_row_and_only_read_on_changed_rows(self):
        path = "all_sprints/SPRINT-FOO-0001.md"
        header = "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n"
        for rows, error in (
            ("| FIELD_START_TIME | someday |\n| FIELD_DURATION | P7D |\n", "a date such as today"),
            ("| FIELD_START_TIME | today |\n| FIELD_DURATION | 2 |\n", "a unit after 2"),
            ("| FIELD_START_TIME | today |\n| FIELD_END_TIME | 2 weeks |\n", "in 2 weeks for a date from today"),
            ("| FIELD_DURATION | 1 month |\n| FIELD_END_TIME | tomorrow |\n", "a FIELD_START_TIME to count months"),
            # The end resolves to a date before the start.
            ("| FIELD_START_TIME | today |\n| FIELD_END_TIME | yesterday |\n", "FIELD_END_TIME must equal FIELD_START_TIME"),
        ):
            with self.subTest(rows=rows):
                sprint = self.write(path, header + rows)
                with self.assertRaisesRegex(ParseError, error) as caught:
                    self.sync_at(datetime(2026, 11, 23, 14, 20, 5, tzinfo=timezone.utc))
                self.assertIn(str(sprint), str(caught.exception))

        # A committed row is not read as a form, even one that was committed before forms were resolved.
        self.write(path, header + "| FIELD_START_TIME | today |\n| FIELD_DURATION | P7D |\n")
        self.commit()
        with self.assertRaisesRegex(ValueError, "Invalid datetime 'today'"):
            ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))

    RUNNING_SPRINT = ("# {title}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n"
                      "| FIELD_DURATION | P7D |\n\n## Tasks\n### TODO\n{todo}### IN_PROGRESS\n### DONE\n")
    BACKLOG_SPRINT = "# {title}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | OPEN |\n\n## Tasks\n### TODO\n{todo}### IN_PROGRESS\n### DONE\n"

    def sync(self):
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))

    def test_task_side_active_backlinks_add_and_remove_the_sprint_row(self):
        cards = self.write_committed_cards({
            "all_tasks/TASK-FOO-0001.md": "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | Ana_Silva |\n| FIELD_STATUS | IN_PROGRESS |\n",
            "all_tasks/TASK-FOO-0002.md": "# Other\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n\n## Sprints\n### Active\n- SPRINT-FOO-0001\n",
            "all_users/Ana_Silva.md": "# Ana Silva\n## Tasks\n- TASK-FOO-0001\n",
            "all_sprints/SPRINT-FOO-0001.md": self.RUNNING_SPRINT.format(title="Sprint", todo="- TASK-FOO-0002 Assignee:[]\n"),
        })
        task, sprint = cards["all_tasks/TASK-FOO-0001.md"], cards["all_sprints/SPRINT-FOO-0001.md"]
        committed = sprint.read_text(encoding="utf-8")
        task.write_text(task.read_text(encoding="utf-8").replace("### Active\n", "### Active\n- SPRINT-FOO-0001\n"),
                        encoding="utf-8")
        self.sync()
        row = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task Assignee:[Ana_Silva]\n"
        self.assertEqual(sprint.read_text(encoding="utf-8"), committed.replace("### IN_PROGRESS\n", "### IN_PROGRESS\n" + row))
        written = {path: path.read_bytes() for path in cards.values()}
        self.sync()
        self.assertEqual({path: path.read_bytes() for path in cards.values()}, written)

        self.commit()
        task.write_text(task.read_text(encoding="utf-8").replace(
            "- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Sprint [RUNNING]\n", ""), encoding="utf-8")
        self.sync()
        self.assertEqual(sprint.read_text(encoding="utf-8"), committed)

    def test_task_side_backlinks_that_need_the_sprint_card_are_reported_at_their_row(self):
        path = "all_tasks/TASK-FOO-0001.md"
        cards = self.write_committed_cards({
            path: "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n",
            "all_sprints/SPRINT-FOO-0001.md": self.BACKLOG_SPRINT.format(title="Backlog", todo=""),
            "all_sprints/SPRINT-FOO-0002.md": "# Closed\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | CLOSED |\n",
            "all_sprints/SPRINT-FOO-0003.md": self.RUNNING_SPRINT.format(title="Running", todo=""),
        })
        committed = cards[path].read_text(encoding="utf-8")
        for heading, sprint, expected in (
            ("Backlog", "SPRINT-FOO-0001", "a row under a status heading in the backlog sprint card"),
            ("Completed", "SPRINT-FOO-0002", "a sprint reopened before adding a task"),
            ("Active", "SPRINT-FOO-0001", "the backlink under ### Backlog, the list for OPEN sprints"),
            ("Backlog", "SPRINT-FOO-0003", "the backlink under ### Active, the list for RUNNING sprints"),
        ):
            with self.subTest(heading=heading, sprint=sprint):
                cards[path].write_text(committed.replace(f"### {heading}\n", f"### {heading}\n- {sprint}\n"),
                                       encoding="utf-8", newline="\n")
                with self.assertRaisesRegex(ParseError, expected) as caught:
                    list(sync_card_changes(self.tracker))
                self.assertIn(f"{cards[path]}\n", str(caught.exception))
                self.assertIn(f"- {sprint}\n", str(caught.exception))

    def backlog_member_cards(self, active_list):
        """Commit TASK-FOO-0001 in two backlog sprints between other rows, and an active sprint without it."""
        backlink = "## Sprints\n### Active\n### Completed\n### Backlog\n"
        return self.write_committed_cards({
            "all_tasks/TASK-FOO-0001.md": "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n" + backlink
                                          + "- SPRINT-FOO-0002\n- SPRINT-FOO-0003\n",
            "all_tasks/TASK-FOO-0002.md": "# Second\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n" + backlink + "- SPRINT-FOO-0002\n",
            "all_tasks/TASK-FOO-0003.md": "# Third\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n" + backlink + "- SPRINT-FOO-0002\n",
            "all_sprints/SPRINT-FOO-0001.md": self.RUNNING_SPRINT.format(title="Running", todo=""),
            "all_sprints/SPRINT-FOO-0002.md": self.BACKLOG_SPRINT.format(
                title="Backlog", todo="- TASK-FOO-0002 Assignee:[]\n- TASK-FOO-0001 Assignee:[]\n- TASK-FOO-0003 Assignee:[]\n"),
            "all_sprints/SPRINT-FOO-0003.md": self.BACKLOG_SPRINT.format(title="Later", todo="- TASK-FOO-0001 Assignee:[]\n"),
            "projects/FOO/sprints/active.md": "# Active\n" + active_list,
            "projects/FOO/sprints/backlog.md": "# Backlog\n- SPRINT-FOO-0002\n- SPRINT-FOO-0003\n",
        })

    def test_joining_an_active_sprint_removes_the_task_from_every_backlog_sprint(self):
        cards = self.backlog_member_cards("- SPRINT-FOO-0001\n")
        sprint = cards["all_sprints/SPRINT-FOO-0001.md"]
        sprint.write_text(sprint.read_text(encoding="utf-8").replace("### TODO\n", "### TODO\n- TASK-FOO-0001\n"),
                          encoding="utf-8")
        self.sync()
        backlog = cards["all_sprints/SPRINT-FOO-0002.md"].read_text(encoding="utf-8")
        self.assertIn("### TODO\n- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Second Assignee:[]\n"
                      "- [TASK-FOO-0003](../all_tasks/TASK-FOO-0003.md) Third Assignee:[]\n### IN_PROGRESS\n", backlog)
        self.assertNotIn("TASK-FOO-0001", cards["all_sprints/SPRINT-FOO-0003.md"].read_text(encoding="utf-8"))
        self.assertIn("### Active\n- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Running [RUNNING]\n"
                      "### Completed\n### Backlog\n## Comments\n",
                      cards["all_tasks/TASK-FOO-0001.md"].read_text(encoding="utf-8"))

    def test_activating_a_backlog_sprint_removes_its_members_from_the_other_backlog_sprints(self):
        cards = self.backlog_member_cards("")
        self.write("projects/FOO/sprints/active.md", "# Active\n- SPRINT-FOO-0003\n")
        self.write("projects/FOO/sprints/backlog.md", "# Backlog\n- SPRINT-FOO-0002\n")
        self.sync()
        self.assertNotIn("TASK-FOO-0001", cards["all_sprints/SPRINT-FOO-0002.md"].read_text(encoding="utf-8"))
        self.assertIn("| FIELD_STATE | RUNNING |", cards["all_sprints/SPRINT-FOO-0003.md"].read_text(encoding="utf-8"))
        self.assertIn("### Active\n- [SPRINT-FOO-0003](../all_sprints/SPRINT-FOO-0003.md) Later [RUNNING]\n"
                      "### Completed\n### Backlog\n## Comments\n",
                      cards["all_tasks/TASK-FOO-0001.md"].read_text(encoding="utf-8"))
        # The other members stay in their backlog sprint.
        self.assertIn("### Backlog\n- [SPRINT-FOO-0002]", cards["all_tasks/TASK-FOO-0002.md"].read_text(encoding="utf-8"))

    def scheduled_sprint_cards(self):
        """Commit a scheduled backlog sprint with two tasks, and the project's lists."""
        sprint = self.BACKLOG_SPRINT.format(title="Sprint", todo="- TASK-FOO-0001 Assignee:[]\n- TASK-FOO-0002 Assignee:[]\n")
        task = "# {}\n## Sprints\n### Backlog\n- SPRINT-FOO-0001\n"
        return self.write_committed_cards({
            "all_tasks/TASK-FOO-0001.md": task.format("First"),
            "all_tasks/TASK-FOO-0002.md": task.format("Second"),
            "all_sprints/SPRINT-FOO-0001.md": sprint.replace(
                "| OPEN |\n", "| OPEN |\n| FIELD_START_TIME | 2026-11-02T09:00:00Z |\n| FIELD_DURATION | P14D |\n"),
            "projects/FOO/sprints/active.md": "# Active\n",
            "projects/FOO/sprints/backlog.md": "# Backlog\n- SPRINT-FOO-0001\n",
            "projects/FOO/sprints/completed.md": "# Completed\n",
        })

    def move_sprint_row(self, source, destination):
        """Move the row of SPRINT-FOO-0001 from the project list `source` to `destination`."""
        self.write(f"projects/FOO/sprints/{source}.md", f"# {source.title()}\n")
        self.write(f"projects/FOO/sprints/{destination}.md", f"# {destination.title()}\n- SPRINT-FOO-0001\n")

    def set_sprint_state(self, state):
        """Set FIELD_STATE of SPRINT-FOO-0001 by hand."""
        path = self.tracker / "all_sprints/SPRINT-FOO-0001.md"
        path.write_text(re.sub(r"\| FIELD_STATE \| \w+ \|", f"| FIELD_STATE | {state} |", path.read_text(encoding="utf-8")),
                        encoding="utf-8", newline="\n")

    def card_bytes(self):
        return {path: path.read_bytes() for path in self.tracker.rglob("*.md")}

    def test_a_sprint_move_with_a_hand_edited_state_writes_the_same_cards_as_the_move_alone(self):
        cards = self.scheduled_sprint_cards()
        source = "backlog"
        for destination, state, day in (("active", "RUNNING", 3), ("backlog", "OPEN", 4), ("active", "RUNNING", 5),
                                        ("completed", "CLOSED", 11), ("active", "RUNNING", 12)):
            with self.subTest(source=source, destination=destination):
                now = datetime(2026, 11, day, 9, tzinfo=timezone.utc)
                self.move_sprint_row(source, destination)
                self.sync_at(now)
                moved = self.card_bytes()
                for name in ("all_tasks/TASK-FOO-0001.md", "all_tasks/TASK-FOO-0002.md"):
                    text = cards[name].read_text(encoding="utf-8")
                    self.assertIn(f"### {destination.title()}\n- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) "
                                  f"Sprint [{state}]\n", text)
                    self.assertEqual(text.count("[SPRINT-FOO-0001]"), 1)

                self.git("checkout", "--", ".")
                self.move_sprint_row(source, destination)
                self.set_sprint_state(state)
                self.sync_at(now)
                self.assertEqual(self.card_bytes(), moved)
                # A later run before the commit keeps the recorded times too.
                self.sync_at(now.replace(hour=10))
                self.assertEqual(self.card_bytes(), moved)
                self.assertEqual(validate_cards(self.tracker)[1], [])
                self.commit()
                source = destination

    def test_activating_a_sprint_with_a_hand_edited_state_removes_its_members_from_the_other_backlog_sprints(self):
        cards = self.backlog_member_cards("")
        other = self.write("all_sprints/SPRINT-FOO-0004.md",
                           self.BACKLOG_SPRINT.format(title="Last", todo="- TASK-FOO-0001 Assignee:[]\n"))
        self.sync()
        self.commit()
        sprint = cards["all_sprints/SPRINT-FOO-0003.md"]
        sprint.write_text(sprint.read_text(encoding="utf-8").replace("| OPEN |", "| RUNNING |").replace(
            "| FIELD_START_TIME | |\n| FIELD_DURATION | |",
            "| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n| FIELD_DURATION | P7D |"), encoding="utf-8")
        self.write("projects/FOO/sprints/active.md", "# Active\n- SPRINT-FOO-0003\n")
        self.write("projects/FOO/sprints/backlog.md", "# Backlog\n- SPRINT-FOO-0002\n- SPRINT-FOO-0004\n")
        self.sync()
        for backlog in (cards["all_sprints/SPRINT-FOO-0002.md"], other):
            self.assertNotIn("TASK-FOO-0001", backlog.read_text(encoding="utf-8"))
        self.assertIn("### TODO\n- [TASK-FOO-0001]", sprint.read_text(encoding="utf-8"))
        self.assertIn("### Active\n- [SPRINT-FOO-0003](../all_sprints/SPRINT-FOO-0003.md) Later [RUNNING]\n"
                      "### Completed\n### Backlog\n## Comments\n",
                      cards["all_tasks/TASK-FOO-0001.md"].read_text(encoding="utf-8"))

    def test_removing_a_member_while_activating_with_a_hand_edited_state_removes_its_backlink(self):
        cards = self.scheduled_sprint_cards()
        self.move_sprint_row("backlog", "active")
        self.set_sprint_state("RUNNING")
        sprint = cards["all_sprints/SPRINT-FOO-0001.md"]
        sprint.write_text(sprint.read_text(encoding="utf-8").replace(
            "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Second Assignee:[]\n", ""), encoding="utf-8")
        self.sync()
        self.assertNotIn("SPRINT-FOO-0001", cards["all_tasks/TASK-FOO-0002.md"].read_text(encoding="utf-8"))
        self.assertIn("### Active\n- [SPRINT-FOO-0001]", cards["all_tasks/TASK-FOO-0001.md"].read_text(encoding="utf-8"))

    def test_moving_a_closed_sprint_to_the_backlog_is_refused_with_and_without_a_state_edit(self):
        self.scheduled_sprint_cards()
        self.move_sprint_row("backlog", "completed")
        self.sync_at(datetime(2026, 11, 11, 9, tzinfo=timezone.utc))
        self.commit()
        for state in ("CLOSED", "OPEN"):
            with self.subTest(state=state):
                self.move_sprint_row("completed", "backlog")
                self.set_sprint_state(state)
                with self.assertRaisesRegex(ParseError, f"SPRINT-FOO-0001.md\nline\\(s\\): 7 - 7\n\\| FIELD_STATE \\| {state} \\|\n"
                                            "mismatches the pattern: a completed sprint reopened through the active list"):
                    list(sync_card_changes(self.tracker))
                self.git("checkout", "--", ".")

    def test_an_impossible_closure_date_is_reported_at_its_row_and_can_be_corrected(self):
        cards = self.scheduled_sprint_cards()
        self.move_sprint_row("backlog", "completed")
        self.sync_at(datetime(2026, 11, 11, 9, tzinfo=timezone.utc))
        self.commit()
        sprint = cards["all_sprints/SPRINT-FOO-0001.md"]
        closed = sprint.read_text(encoding="utf-8")
        row = "| FIELD_CLOSED_AT | 2026-11-11T09:00:00Z |"
        bad_row = "| FIELD_CLOSED_AT | 2026-99-99T00:00:00Z |"
        self.assertIn(row, closed)
        sprint.write_text(closed.replace(row, bad_row).replace("# Sprint\n", "# Renamed\n"), encoding="utf-8", newline="\n")
        number = closed.splitlines().index(row) + 1
        expected = f"file: {sprint}\nline(s): {number} - {number}\n{bad_row}\nmismatches the pattern: month must be in 1..12"
        before = self.card_bytes()
        with self.assertRaises(ParseError) as caught:
            list(sync_card_changes(self.tracker))
        self.assertIn(expected, str(caught.exception))
        self.assertEqual(self.card_bytes(), before)
        diagnostic, = validate_cards(self.tracker)[1]
        self.assertIn(expected, diagnostic)

        # Once committed, the date can still be corrected.
        sprint.write_text(closed.replace(row, bad_row), encoding="utf-8")
        self.commit()
        sprint.write_text(closed, encoding="utf-8")
        self.sync()
        self.assertEqual(sprint.read_text(encoding="utf-8"), closed)
        self.assertEqual(validate_cards(self.tracker)[1], [])

    def test_the_checker_reports_a_sprint_state_that_differs_from_its_project_list(self):
        cards = self.scheduled_sprint_cards()
        sprint = cards["all_sprints/SPRINT-FOO-0001.md"]
        committed = sprint.read_text(encoding="utf-8")
        for name, state, actual in (("active", "RUNNING", "OPEN"), ("backlog", "OPEN", "RUNNING"),
                                    ("completed", "CLOSED", "OPEN")):
            with self.subTest(list=name):
                for other in ("active", "backlog", "completed"):
                    self.write(f"projects/FOO/sprints/{other}.md", "# List\n" + ("- SPRINT-FOO-0001\n" if other == name else ""))
                self.set_sprint_state(actual)
                diagnostic, = validate_cards(self.tracker)[1]
                self.assertIn(f"file: {sprint}\nline(s): 7 - 7\n| FIELD_STATE | {actual} |\nmismatches the pattern: {state}, the "
                              f"state of projects/FOO/sprints/{name}.md; to change the state, move the sprint's row to "
                              "another list", diagnostic)
                self.set_sprint_state(state)
                self.assertEqual(validate_cards(self.tracker)[1], [])

        # A card without the row reads as OPEN and is reported at its fields.
        sprint.write_text(committed.replace("| FIELD_STATE | OPEN |\n", ""), encoding="utf-8")
        diagnostic, = validate_cards(self.tracker)[1]
        self.assertIn(f"file: {sprint}\nline(s): 3 - ", diagnostic)
        self.assertIn("CLOSED, the state of projects/FOO/sprints/completed.md", diagnostic)

        # A sprint that cannot be read is reported once, for that.
        sprint.write_text(committed.replace("| OPEN |", "| PAUSED |"), encoding="utf-8")
        diagnostic, = validate_cards(self.tracker)[1]
        self.assertNotIn("the state of", diagnostic)

        sprint.write_text(committed, encoding="utf-8")
        self.write("projects/FOO/sprints/completed.md", "# Completed\n")
        self.assertEqual(validate_cards(self.tracker)[1], [])

    @staticmethod
    def epic(title, *rows):
        return f"# {title}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n\n## Linked epics\n" + "".join(f"{row}\n" for row in rows)

    def assert_epic_edit_reported(self, cards, name, old, new, expected):
        path = cards[name]
        committed = path.read_text(encoding="utf-8")
        path.write_text(committed.replace(old, new), encoding="utf-8")
        with self.assertRaisesRegex(ParseError, expected) as caught:
            list(sync_card_changes(self.tracker))
        self.assertIn(f"{path}\n", str(caught.exception))
        path.write_text(committed, encoding="utf-8")

    def test_a_second_parent_is_reported_at_the_added_row_from_either_side(self):
        cards = self.write_committed_cards({
            "all_epics/EPIC-FOO-0001.md": self.epic("Parent", "- EPIC-FOO-0002"),
            "all_epics/EPIC-FOO-0002.md": self.epic("Child", "- has parent EPIC-FOO-0001"),
            "all_epics/EPIC-FOO-0003.md": self.epic("Other"),
        })
        expected = "one parent for EPIC-FOO-0002, which EPIC-FOO-0001 still lists as its child"
        self.assert_epic_edit_reported(cards, "all_epics/EPIC-FOO-0003.md", "## Linked epics\n",
                                       "## Linked epics\n- EPIC-FOO-0002\n", expected)
        self.assert_epic_edit_reported(cards, "all_epics/EPIC-FOO-0002.md", "## Linked epics\n",
                                       "## Linked epics\n- has parent EPIC-FOO-0003\n", expected)

    def test_a_link_that_closes_an_epic_cycle_is_reported(self):
        cards = self.write_committed_cards({
            "all_epics/EPIC-FOO-0001.md": self.epic("One", "- EPIC-FOO-0002"),
            "all_epics/EPIC-FOO-0002.md": self.epic("Two", "- has parent EPIC-FOO-0001", "- EPIC-FOO-0003"),
            "all_epics/EPIC-FOO-0003.md": self.epic("Three", "- has parent EPIC-FOO-0002"),
        })
        self.assert_epic_edit_reported(cards, "all_epics/EPIC-FOO-0003.md", "## Tasks\n", "- EPIC-FOO-0001\n## Tasks\n",
                                       "an epic tree without a cycle, but EPIC-FOO-0001 is above EPIC-FOO-0003")
        self.assert_epic_edit_reported(cards, "all_epics/EPIC-FOO-0001.md", "## Linked epics\n",
                                       "## Linked epics\n- has parent EPIC-FOO-0003\n",
                                       "an epic tree without a cycle, but EPIC-FOO-0001 is above EPIC-FOO-0003")

    def test_moving_a_child_between_parents_in_one_change_passes_in_either_path_order(self):
        for old, new in (("0001", "0003"), ("0003", "0001")):
            with self.subTest(old=old, new=new):
                cards = self.write_committed_cards({
                    f"all_epics/EPIC-FOO-{old}.md": self.epic("Old", "- EPIC-FOO-0002"),
                    "all_epics/EPIC-FOO-0002.md": self.epic("Child", f"- has parent EPIC-FOO-{old}"),
                    f"all_epics/EPIC-FOO-{new}.md": self.epic("New"),
                })
                old_card, new_card = cards[f"all_epics/EPIC-FOO-{old}.md"], cards[f"all_epics/EPIC-FOO-{new}.md"]
                old_card.write_text(old_card.read_text(encoding="utf-8").replace(
                    "- [EPIC-FOO-0002](EPIC-FOO-0002.md)\n", ""), encoding="utf-8")
                new_card.write_text(new_card.read_text(encoding="utf-8").replace(
                    "## Linked epics\n", "## Linked epics\n- EPIC-FOO-0002\n"), encoding="utf-8")
                self.sync()
                child = cards["all_epics/EPIC-FOO-0002.md"].read_text(encoding="utf-8")
                self.assertIn(f"## Linked epics\n- has parent [EPIC-FOO-{new}](EPIC-FOO-{new}.md) New\n## Tasks\n", child)

    def test_the_checker_reports_a_committed_epic_cycle_and_second_parent(self):
        self.write("all_epics/EPIC-FOO-0001.md", self.epic("One", "- EPIC-FOO-0002"))
        self.write("all_epics/EPIC-FOO-0002.md", self.epic("Two", "- EPIC-FOO-0003"))
        self.write("all_epics/EPIC-FOO-0003.md", self.epic("Three", "- EPIC-FOO-0001"))
        self.write("all_epics/EPIC-FOO-0004.md", self.epic("Four", "- EPIC-FOO-0002"))
        _, diagnostics = validate_cards(self.tracker)
        self.assertEqual(len(diagnostics), 2, diagnostics)
        self.assertIn("EPIC-FOO-0004.md\nline(s): 9 - 9\n- EPIC-FOO-0002\n"
                      "mismatches the pattern: one parent for EPIC-FOO-0002, already a child of EPIC-FOO-0001",
                      diagnostics[0])
        self.assertIn("EPIC-FOO-0003.md\nline(s): 9 - 9\n- EPIC-FOO-0001\n"
                      "mismatches the pattern: an epic tree without the cycle "
                      "EPIC-FOO-0001 -> EPIC-FOO-0002 -> EPIC-FOO-0003 -> EPIC-FOO-0001", diagnostics[1])

    def test_the_checker_reports_a_broken_configuration_once_and_each_broken_project_override(self):
        self.write("all_tasks/TASK-FOO-0001.md", "# Task\n")
        self.write("all_users/Ana_Silva.md", "# Ana Silva\n## Epics\n- EPIC-FOO-0009\n")
        self.write("projects/FOO/readme.md", "# FOO\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_SHORTNAME | FOO |\n")
        permissions = self.write("CONFIG/permissions.md", "## Grants\n\n```json\n{\"version\": 2, \"grants\": []}\n```\n")
        self.write("projects/FOO/config.md", "## Sprint settings\n\n```json\n{\"version\": 1, \"taskStatusOrder\": []}\n```\n")
        _, diagnostics = validate_cards(self.tracker)
        configuration = [message for message in diagnostics if "CONFIG" in message or "config.md" in message]
        self.assertEqual(len(configuration), 1, diagnostics)
        self.assertIn(f"file: {permissions}\nline(s): 3 - 5", configuration[0])
        self.assertIn("Unsupported permissions version 2. Expected 1", configuration[0])
        # Tasks, epics, and projects need the configuration, so they are not reported again. A profile is still checked.
        self.assertTrue(any("an existing card all_epics/EPIC-FOO-0009.md" in message for message in diagnostics))

        shutil.copy2(GIT_STORE / "starter/CONFIG/permissions.md", permissions)
        _, diagnostics = validate_cards(self.tracker)
        override, = [message for message in diagnostics if "config.md" in message]
        self.assertIn(f"file: {self.tracker / 'projects/FOO/config.md'}\nline(s): 3 - 5", override)
        self.assertIn("taskStatusOrder misses the workflow values: 'TODO', 'IN_PROGRESS', 'DONE'", override)

    def test_compare_refuses_a_broken_working_configuration_before_reading_cards(self):
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | TODO |\n")
        self.commit()
        task.write_text("# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | DONE |\n", encoding="utf-8")
        settings = self.write("CONFIG/repository.md", "## Settings\n\n```json\n{\"formatVersion\": 1}\n```\n")
        with self.assertRaisesRegex(ValueError, "working CONFIG: \nfile: .*repository.md\nline\\(s\\): 3 - 5") as caught:
            list(sync_card_changes(self.tracker))
        self.assertIn("Settings needs keys: configVersion, defaultBranch", str(caught.exception))
        self.assertEqual(task.read_text(encoding="utf-8"), "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | DONE |\n")
        self.assertTrue(settings.is_file())

    def test_the_historical_store_reads_the_committed_configuration(self):
        self.write("all_tasks/TASK-FOO-0001.md", "# Task\n")
        self.commit()
        self.write("all_tasks/TASK-FOO-0001.md", "# Renamed task\n")
        self.write("CONFIG/repository.md", '## Settings\n\n```json\n{"formatVersion": 1, "defaultBranch": "master", "configVersion": 1, "migrations": [], '
                   '"taskWorkflow": {"values": ["BACKLOG", "DOING", "DONE"], "default": "BACKLOG"}}\n```\n')
        with closing(read_card_pairs(self.tracker)) as pairs:
            _, old, working = next(pairs)
            self.assertEqual(old.store.configuration.task_workflow.values, ("TODO", "IN_PROGRESS", "DONE"))
            self.assertEqual(working.store.configuration.task_workflow.values, ("BACKLOG", "DOING", "DONE"))

    def test_missing_link_targets_and_invalid_values_are_reported_at_their_row(self):
        path = "all_tasks/TASK-FOO-0001.md"
        # The committed card links to a card that does not exist.
        gone = "## Depends on\n- is blocked by [TASK-FOO-0002](TASK-FOO-0002.md) Gone\n"
        task = self.write(path, "# Task\n" + gone)
        self.commit()
        for text, row, expected in (
            ("# Task\n## Depends on\n- is blocked by TASK-FOO-0009\n", "line(s): 3 - 3\n- is blocked by TASK-FOO-0009",
             "an existing card all_tasks/TASK-FOO-0009.md"),
            ("# Task\n## Epics\n- EPIC-FOO-0009\n" + gone, "line(s): 3 - 3\n- EPIC-FOO-0009",
             "an existing card all_epics/EPIC-FOO-0009.md"),
            ("# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | UNKNOWN |\n" + gone, "line(s): 6 - 6\n| FIELD_STATUS | UNKNOWN |",
             "'UNKNOWN' is not one of the declared values"),
        ):
            with self.subTest(text=text):
                self.write(path, text)
                with self.assertRaisesRegex(ParseError, expected) as caught:
                    list(sync_card_changes(self.tracker))
                self.assertIn(f"{task}\n{row}", str(caught.exception))

        # Removing the link to the missing card is how it is fixed, so it needs no update in that card.
        self.write(path, "# Task\n## Depends on\n")
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertNotIn("TASK-FOO-0002", task.read_text(encoding="utf-8"))

    def test_sync_keeps_crlf_endings_and_a_second_run_changes_no_file(self):
        task = self.write("all_tasks/TASK-FOO-0001.md")
        task.write_bytes(b"# Task\r\n## Fields\r\n\r\n| Name | Value |\r\n| --- | --- |\r\n| FIELD_ID | TASK-FOO-0001 |\r\n| FIELD_STATUS | TODO |\r\n\r\n"
                         b"## Sprints\r\n### Active\r\n- SPRINT-FOO-0001\r\n")
        sprint = self.write("all_sprints/SPRINT-FOO-0001.md")
        sprint.write_bytes(b"# Sprint\r\n## Fields\r\n\r\n| Name | Value |\r\n| --- | --- |\r\n| FIELD_ID | SPRINT-FOO-0001 |\r\n| FIELD_STATE | RUNNING |\r\n"
                           b"| FIELD_START_TIME | 2026-11-23T09:00:00Z |\r\n"
                           b"| FIELD_DURATION | P7D |\r\n\r\n## Tasks\r\n### TODO\r\n- TASK-FOO-0001 Assignee:[]\r\n")
        # Commit the cards in their written form, which keeps CRLF.
        storage = ObjectStorage(self.tracker)
        for card in (task, sprint):
            storage.get_object(create_id_from_path(card.relative_to(self.tracker))).write()
        self.commit()
        task.write_bytes(task.read_bytes().replace(b"| TODO |", b"| DONE |"))

        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        for card in (task, sprint):
            lines = card.read_bytes().splitlines(keepends=True)
            self.assertEqual({line[len(line.rstrip(b"\r\n")):] for line in lines}, {b"\r\n"}, card.name)
        self.assertIn(b"### DONE\r\n- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task Assignee:[]\r\n", sprint.read_bytes())
        written = {card: card.read_bytes() for card in (task, sprint)}
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertEqual({card: card.read_bytes() for card in (task, sprint)}, written)

    def test_moved_sprint_row_is_written_in_canonical_form_so_a_second_sync_changes_nothing(self):
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n"
                          "| FIELD_ASSIGNEE | |\n| FIELD_STATUS | TODO |\n\n## Sprints\n### Active\n- SPRINT-FOO-0001\n")
        # The committed sprint was never written by the model: a shorthand row and only a TODO heading.
        sprint = self.write("all_sprints/SPRINT-FOO-0001.md",
                            "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | SPRINT-FOO-0001 |\n| FIELD_STATE | RUNNING |\n"
                            "| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n| FIELD_DURATION | P7D |\n\n"
                            "## Tasks\n### TODO\n- TASK-FOO-0001 Assignee:[Ana_Silva]\n")
        self.commit()
        task.write_text(task.read_text(encoding="utf-8").replace("| TODO |", "| DONE |"), encoding="utf-8")

        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        # The row keeps its own marker, not the task's empty assignee.
        self.assertIn("### DONE\n- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Task Assignee:[Ana_Silva]\n",
                      sprint.read_text(encoding="utf-8"))
        written = {card: card.read_bytes() for card in (task, sprint)}
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertEqual({card: card.read_bytes() for card in (task, sprint)}, written)

    def test_task_status_leaves_a_row_already_in_its_group_and_rejects_a_row_moved_elsewhere(self):
        path = "all_tasks/TASK-FOO-0001.md"
        task = "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATUS | {} |\n\n## Sprints\n### Active\n- SPRINT-FOO-0001\n"
        self.write(path, task.format("DONE"))
        row = "- TASK-FOO-0001 Assignee:[]\n"
        sprint_header = ("# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n"
                         "| FIELD_DURATION | P7D |\n\n## Tasks\n")
        sprint = self.write("all_sprints/SPRINT-FOO-0001.md", sprint_header + "### TODO\n### IN_PROGRESS\n### DONE\n" + row)
        self.commit()
        for layout, status, error in (
            # Git marks the row as inserted in TODO, so it counts as an edit.
            ("### TODO\n" + row + "### IN_PROGRESS\n### DONE\n", "TODO", None),
            ("### TODO\n" + row + "### IN_PROGRESS\n### DONE\n", "IN_PROGRESS", "conflicts with the change in task"),
            # Git marks only the moved TODO heading, so the unchanged row under it counts as new.
            ("### IN_PROGRESS\n### DONE\n### TODO\n" + row, "TODO", None),
            ("### IN_PROGRESS\n### DONE\n### TODO\n" + row, "IN_PROGRESS", "conflicts with the change in task"),
        ):
            with self.subTest(layout=layout, status=status):
                sprint.write_text(sprint_header + layout, encoding="utf-8", newline="\n")
                self.write(path, task.format(status))
                old, working = index_card_items(read_card_pairs(self.tracker))
                # Compare only the task root, so the sprint's own handlers do not run first.
                roots = {identifier: card for identifier, card in working.items() if identifier.id == "TASK-FOO-0001"}
                if error is None:
                    compare_card_items(old, roots)
                    (card,) = roots.values()
                    (link,) = card.entity.active_sprints[0].get_target().groups["TODO"]
                    self.assertEqual(link.original.get_text(), row)
                else:
                    with self.assertRaisesRegex(ParseError, error):
                        compare_card_items(old, roots)

    def test_rows_under_a_renamed_or_added_heading_are_new_but_a_title_change_keeps_them(self):
        path = "all_sprints/SPRINT-FOO-0001.md"
        rows = "- TASK-FOO-0001 Assignee:[]\n- TASK-FOO-0002 Assignee:[]\n"
        self.write(path, "# Sprint\n## Tasks\n### TODO\n" + rows + "### IN_PROGRESS\n### DONE\n")
        self.commit()
        for text, new in (
            ("# Renamed sprint\n## Tasks\n### TODO\n" + rows + "### IN_PROGRESS\n### DONE\n", False),
            # In both edits Git marks only heading lines.
            ("# Sprint\n## Tasks\n### DONE\n" + rows + "### IN_PROGRESS\n### TODO\n", True),
            ("# Sprint\n## Tasks\n### TODO\n### DONE\n" + rows + "### IN_PROGRESS\n", True),
        ):
            with self.subTest(text=text):
                self.write(path, text)
                sprint = ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))
                links = [*sprint.groups["TODO"], *sprint.groups["DONE"]]
                self.assertEqual([link.has_changes() for link in links], [new, new])

    def test_sprint_row_without_a_marker_takes_the_task_assignee(self):
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Assigned\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | Ana_Silva |\n")
        self.write("all_tasks/TASK-FOO-0002.md", "# Unassigned\n")
        header = ("# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | RUNNING |\n| FIELD_START_TIME | 2026-11-23T09:00:00Z |\n"
                  "| FIELD_DURATION | P7D |\n\n## Tasks\n### TODO\n### IN_PROGRESS\n")
        sprint = self.write("all_sprints/SPRINT-FOO-0001.md", header + "### DONE\n")
        self.commit()
        sprint.write_text(header + "- [TASK-FOO-0003]\n### DONE\n", encoding="utf-8")
        with self.assertRaisesRegex(ParseError, "an existing task TASK-FOO-0003"):
            list(read_card_pairs(self.tracker))

        sprint.write_text(header + "- [TASK-FOO-0001]\n- TASK-FOO-0002\n### DONE\n", encoding="utf-8")
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertIn("### IN_PROGRESS\n- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Assigned Assignee:[Ana_Silva]\n"
                      "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Unassigned Assignee:[]\n",
                      sprint.read_text(encoding="utf-8"))
        task_text = task.read_text(encoding="utf-8")
        self.assertIn("| FIELD_ASSIGNEE | Ana_Silva |\n| FIELD_STATUS | IN_PROGRESS |\n", task_text)
        self.assertIn("### Active\n- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Sprint [RUNNING]\n", task_text)

    def test_task_comments_load_and_are_written_unchanged(self):
        path = "all_tasks/TASK-FOO-0001.md"
        first, second = "4e7bdaca-28af-4a1a-b3a9-cc7dcc430370", "0b6f1c2e-5d4a-4f3b-9e8d-7c6b5a4f3e2d"
        comments = (
            f"## Comments\n\n### COMMENT-{first}\n\n_**vitek** / 2026-11-19T09:00:00Z_\n\nEnable the pilot.\n\n"
            "#### Details\n```markdown\n### Not a comment\n## Not a section\n```\n"
            f"### COMMENT-{second}\n\n_**ana** / 2026-11-20T10:30:00Z_\n"
        )
        task = self.write(path, "# Task\n## Fields\n## Description\nText\n" + comments)
        entity = ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))
        self.assertEqual([
            (comment.comment_id, comment.author.normalized, comment.created_at.normalized)
            for comment in entity.document.comment_section.parsed_comments
        ], [(f"COMMENT-{first}", "vitek", "2026-11-19T09:00:00Z"), (f"COMMENT-{second}", "ana", "2026-11-20T10:30:00Z")])
        entity.write()
        text = task.read_text(encoding="utf-8")
        self.assertIn("## Description\nText\n## Epics\n", text)
        self.assertTrue(text.endswith(comments))

    def test_epic_comments_load_and_are_written_unchanged(self):
        path = "all_epics/EPIC-FOO-0001.md"
        first, second = "4e7bdaca-28af-4a1a-b3a9-cc7dcc430370", "0b6f1c2e-5d4a-4f3b-9e8d-7c6b5a4f3e2d"
        comments = (
            f"## Comments\n\n### COMMENT-{first}\n\n_**vitek** / 2026-11-19T09:00:00Z_\n\nSplit the epic.\n\n#### Why\nIt is too large.\n"
            f"### COMMENT-{second}\n\n_**ana** / 2026-11-20T10:30:00Z_\n"
        )
        epic = self.write(path, "# Epic\n## Fields\n## Description\nText\n" + comments)
        entity = ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))
        self.assertEqual([
            (comment.comment_id, comment.author.normalized, comment.created_at.normalized)
            for comment in entity.document.comment_section.parsed_comments
        ], [(f"COMMENT-{first}", "vitek", "2026-11-19T09:00:00Z"), (f"COMMENT-{second}", "ana", "2026-11-20T10:30:00Z")])
        entity.write()
        text = epic.read_text(encoding="utf-8")
        self.assertIn("## Description\nText\n## Linked epics\n## Tasks\n", text)
        self.assertTrue(text.endswith(comments))

    def test_writing_an_epic_without_comments_adds_an_empty_comments_section(self):
        path = "all_epics/EPIC-FOO-0001.md"
        text = (
            "# Epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0001 |\n| FIELD_ASSIGNEE | |\n\n"
            "## Description\nText\n## Linked epics\n## Tasks\n"
        )
        epic = self.write(path, text)
        ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path))).write()
        self.assertEqual(epic.read_text(encoding="utf-8"), text + "## Comments\n")

    def test_malformed_epic_comment_record_is_a_parse_error(self):
        path = "all_epics/EPIC-FOO-0001.md"
        self.write(path, "# Epic\n## Comments\n### COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370\n"
                         "Split the epic.\n")
        error = "EPIC-FOO-0001.md\\nline\\(s\\): 3 - 4\\n### COMMENT-(.|\\n)*_\\*\\*<author>\\*\\* / <YYYY-MM-DDTHH:MM:SSZ>_ on"
        with self.assertRaisesRegex(ParseError, error):
            ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))

    @unittest.skipIf(os.path.exists(__file__.swapcase()), "the file system ignores case")
    def test_the_checker_reports_a_card_name_that_differs_only_in_case_and_skips_the_card(self):
        self.write("all_users/Ana_Silva.md", "# Ana Silva\n")
        # The repeated card is broken too, but only its name is reported.
        self.write("all_users/ana_silva.md", "# Ana Silva\n## Tasks\nNot a link\n")
        self.write("all_users/Ben_Lee.md", "# Ben Lee\n")
        self.assertEqual(validate_cards(self.tracker), (2, [
            "all_users/ana_silva.md: the name differs only in case from all_users/Ana_Silva.md; rename or remove one of them",
        ]))

    def test_the_checker_reports_a_comment_id_reused_across_task_and_epic_cards(self):
        comment = (
            "## Comments\n### COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370\n"
            "\n_**vitek** / 2026-11-19T09:00:00Z_\n"
        )
        first = self.write("all_epics/EPIC-FOO-0001.md", "# First\n" + comment)
        self.write("all_epics/EPIC-FOO-0002.md", "# Second\n" + comment)
        self.write("all_tasks/TASK-FOO-0001.md", "# Task\n" + comment.replace("4e7bdaca", "4E7BDACA"))
        diagnostics = validate_cards(self.tracker)[1]
        reused = [message for message in diagnostics if "a comment ID not already used" in message]
        self.assertEqual(len(reused), 2, diagnostics)
        for message, card in zip(reused, ("all_epics/EPIC-FOO-0002.md", "all_tasks/TASK-FOO-0001.md")):
            self.assertIn(f"{Path(card)}\nline(s): 3 - 3\n### COMMENT-", message)
            self.assertTrue(message.endswith(f"\nmismatches the pattern: a comment ID not already used in {first}"), message)

    def test_a_comment_id_reused_in_a_card_with_comments_out_of_order_is_reported_at_its_source_line(self):
        def record(uuid, day):
            return f"### COMMENT-{uuid}\n\n_**vitek** / 2026-11-{day}T09:00:00Z_\n\nText.\n\n\n"

        reused, other = "4e7bdaca-28af-4a1a-b3a9-cc7dcc430370", "0b6f1c2e-5d4a-4f3b-9e8d-7c6b5a4f3e2d"
        first = self.write("all_epics/EPIC-FOO-0001.md", "# First\n## Comments\n" + record(reused, 19))
        # Ordering the records moves the reused heading from line 3 to the end.
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Comments\n" + record(reused, 21) + record(other, 20))
        diagnostic, = validate_cards(self.tracker)[1]
        self.assertIn(f"file: {task}\nline(s): 3 - 3\n### COMMENT-{reused}\n"
                      f"mismatches the pattern: a comment ID not already used in {first}", diagnostic)

    def test_an_account_the_author_line_cannot_hold_is_reported_at_the_draft_heading(self):
        self.git("config", "fusitask.account", "a*b")
        section = "## Comments\n### COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370\n\n_**vitek** / 2026-11-19T09:00:00Z_\n"
        text = "# Task\n" + section + "### COMMENT\nNew.\n"
        task = self.write("all_tasks/TASK-FOO-0001.md", text)
        with self.assertRaises(ParseError) as caught:
            list(sync_card_changes(self.tracker))
        self.assertRegex(str(caught.exception), f"file: {re.escape(str(task))}\nline\\(s\\): 6 - 6\n### COMMENT-")
        self.assertEqual(task.read_text(encoding="utf-8"), text)

    def test_lines_below_a_filled_draft_keep_their_source_line_numbers(self):
        self.git("config", "fusitask.account", "ana")
        reused = "### COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370"
        record = f"{reused}\n\n_**vitek** / 2026-11-19T09:00:00Z_\n"
        self.write("all_epics/EPIC-FOO-0001.md", "# First\n## Comments\n" + record)
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Comments\n### COMMENT\nNew.\n\n" + record)
        diagnostic, = validate_cards(self.tracker)[1]
        self.assertIn(f"file: {task}\nline(s): 6 - 6\n{reused}\n", diagnostic)

    def test_compare_fills_draft_comments_in_tasks_and_epics(self):
        self.git("config", "fusitask.account", "ana")
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Comments\n### COMMENT\nCheck the postcode.\n")
        body = "First.\n#### Details\n```markdown\n### Not a comment\n```\n"
        epic = self.write("all_epics/EPIC-FOO-0001.md", f"# Epic\n## Comments\n### COMMENT\n{body}### COMMENT\nSecond.\n")
        with patch("fusitask.model.object_storage.datetime") as clock:
            clock.now.return_value = datetime(2026, 11, 23, 9, 0, 5, 123456, tzinfo=timezone.utc)
            list(sync_card_changes(self.tracker))
        record = re.compile(
            r"### COMMENT-([0-9a-f-]{36})\n\n_\*\*ana\*\* / 2026-11-23T09:00:05Z_\n\n"
        )
        task_text = task.read_text(encoding="utf-8")
        task_id, = record.findall(task_text)
        self.assertTrue(task_text.endswith(
            f"## Comments\n### COMMENT-{task_id}\n\n_**ana** / 2026-11-23T09:00:05Z_\n"
            "\nCheck the postcode.\n"
        ), task_text)
        epic_text = epic.read_text(encoding="utf-8")
        first, second = record.findall(epic_text)
        self.assertNotEqual(first, second)
        self.assertIn(f"2026-11-23T09:00:05Z_\n\n{body}### COMMENT-{second}\n", epic_text)
        self.assertTrue(epic_text.endswith("\n\nSecond.\n"))
        entity = ObjectStorage(self.tracker).get_object(create_id_from_path(Path("all_epics/EPIC-FOO-0001.md")))
        self.assertEqual([comment.comment_id for comment in entity.document.comment_section.parsed_comments],
                         [f"COMMENT-{first}", f"COMMENT-{second}"])
        self.assertEqual(validate_cards(self.tracker)[1], [])
        # Committed records keep their IDs.
        self.commit()
        written = task_text, epic_text
        task.write_text(task_text + "Edited.\n", encoding="utf-8")
        list(sync_card_changes(self.tracker))
        self.assertEqual((task.read_text(encoding="utf-8"), epic.read_text(encoding="utf-8")),
                         (task_text + "Edited.\n", epic_text))

    def test_a_draft_comment_without_fusitask_account_is_a_parse_error_and_writes_nothing(self):
        text = "# Task\n## Comments\n### COMMENT\nCheck the postcode.\n"
        task = self.write("all_tasks/TASK-FOO-0001.md", text)
        isolated = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        with patch.dict(os.environ, isolated), self.assertRaisesRegex(
            ValueError, "line\\(s\\): 3 - 3\n### COMMENT\nSet fusitask.account"
        ):
            list(sync_card_changes(self.tracker))
        self.assertEqual(task.read_text(encoding="utf-8"), text)

    def test_a_new_card_gives_each_full_comment_record_a_new_id(self):
        self.git("config", "fusitask.account", "ana")
        text = (
            "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n| FIELD_ASSIGNEE | |\n| FIELD_STATUS | TODO |\n\n"
            "## Description\n## Epics\n## Depends on\n## Sprints\n### Active\n### Completed\n### Backlog\n"
            "## Comments\n\n### COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370\n\n_**vitek** / 2026-11-19T09:00:00Z_\n\nKeep it.\n"
        )
        task = self.write("all_tasks/TASK-FOO-0001.md", text)
        list(sync_card_changes(self.tracker))
        written = task.read_text(encoding="utf-8")
        new_id, = re.findall(r"### COMMENT-([0-9a-f-]{36})\n", written)
        self.assertNotEqual(new_id, "4e7bdaca-28af-4a1a-b3a9-cc7dcc430370")
        self.assertEqual(written, text.replace("4e7bdaca-28af-4a1a-b3a9-cc7dcc430370", new_id))

    COMMENT = "### COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370\n\n_**vitek** / 2026-11-19T09:00:00Z_\n\nKeep it.\n"
    OTHER_COMMENT = "### COMMENT-0b6f1c2e-5d4a-4f3b-9e8d-7c6b5a4f3e2d\n\n_**ana** / 2026-11-20T09:00:00Z_\n\nLater.\n"

    def test_a_comment_record_copied_with_its_id_gets_a_new_id(self):
        epic = self.write("all_epics/EPIC-FOO-0001.md", "# Epic\n## Comments\n" + self.COMMENT)
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Comments\n")
        self.commit()
        epic_text = epic.read_text(encoding="utf-8")
        task.write_text("# Task\n## Comments\n" + self.COMMENT, encoding="utf-8")
        list(sync_card_changes(self.tracker))
        task_text = task.read_text(encoding="utf-8")
        new_id, = re.findall(r"### COMMENT-([0-9a-f-]{36})\n", task_text)
        self.assertIn(self.COMMENT.replace("4e7bdaca-28af-4a1a-b3a9-cc7dcc430370", new_id), task_text)
        self.assertEqual(epic.read_text(encoding="utf-8"), epic_text)
        self.assertEqual(validate_cards(self.tracker)[1], [])

    def test_a_deleted_or_renamed_committed_comment_is_reported_and_an_edited_body_keeps_its_id(self):
        committed = "# Task\n## Comments\n" + self.COMMENT + "\n" + self.OTHER_COMMENT
        task = self.write("all_tasks/TASK-FOO-0001.md", committed)
        self.commit()
        for case, text in (
            ("deleted", "# Task\n## Comments\n" + self.OTHER_COMMENT),
            ("renamed", committed.replace("4e7bdaca-28af-4a1a", "1a991fdf-1bb7-4ce2")),
        ):
            with self.subTest(case=case):
                task.write_text(text, encoding="utf-8", newline="\n")
                with self.assertRaises(ParseError) as caught:
                    list(sync_card_changes(self.tracker))
                self.assertIn("TASK-FOO-0001.md\nline(s): 2 - 2\n## Comments\nmismatches the pattern: "
                              "the record ### COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370, as in the committed card",
                              str(caught.exception))
                self.assertEqual(task.read_text(encoding="utf-8"), text)

        task.write_text(committed.replace("Keep it.", "Keep it, edited."), encoding="utf-8", newline="\n")
        list(sync_card_changes(self.tracker))
        self.assertIn(self.COMMENT.replace("Keep it.", "Keep it, edited."), task.read_text(encoding="utf-8"))

    def test_the_comment_template_line_is_ignored_and_kept(self):
        self.git("config", "fusitask.account", "ana")
        hint = "<!-- ### COMMENT -->\n"
        record = (
            "### COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370\n"
            "\n_**vitek** / 2026-11-19T09:00:00Z_\n\nKeep it.\n"
        )
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Comments\n" + hint + "\n" + record)
        epic = self.write("all_epics/EPIC-FOO-0001.md", "# Epic\n## Comments\n" + hint + "### COMMENT\nNew.\n")
        storage = ObjectStorage(self.tracker)
        task_comments = storage.get_object(create_id_from_path(Path("all_tasks/TASK-FOO-0001.md"))).document.comment_section
        epic_comments = storage.get_object(create_id_from_path(Path("all_epics/EPIC-FOO-0001.md"))).document.comment_section
        self.assertEqual([comment.comment_id for comment in task_comments.parsed_comments],
                         ["COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370"])
        self.assertEqual(len(epic_comments.parsed_comments), 1)
        storage.sync()
        self.assertTrue(task.read_text(encoding="utf-8").endswith("## Comments\n" + hint + "\n" + record))
        self.assertRegex(epic.read_text(encoding="utf-8"), "## Comments\n" + re.escape(hint) + "### COMMENT-[0-9a-f-]{36}\n")

    def test_comment_records_are_written_oldest_first(self):
        def record(uuid, created_at, body):
            return f"### COMMENT-{uuid}\n\n_**ana** / {created_at}_\n\n{body}\n"

        newest = record("1a991fdf-1bb7-4ce2-9641-66ed56b62ccc", "2026-12-17T12:39:52Z", "Newest.\n")
        oldest = record("3aeb1ee2-80fb-443b-8721-b1fe1d853b12", "2026-12-17T12:37:49Z", "Oldest.\n#### Details\nKept.\n")
        tied = record("2eb8a54d-38a3-47ed-9e45-6b8c504e4101", "2026-12-17T12:39:32Z", "Tied first.\n")
        tied_second = record("0b6f1c2e-5d4a-4f3b-9e8d-7c6b5a4f3e2d", "2026-12-17T12:39:32Z", "Tied second.")
        head = "## Comments\n<!-- ### COMMENT -->\n"
        epic = self.write("all_epics/EPIC-FOO-0001.md", "# Epic\n" + head + newest + oldest + tied + tied_second)
        ObjectStorage(self.tracker).get_object(create_id_from_path(Path("all_epics/EPIC-FOO-0001.md"))).write()
        written = epic.read_text(encoding="utf-8")
        # Moved records are joined by one blank line, and the last one ends without one.
        expected = "\n".join(text.rstrip("\n") + "\n" for text in (oldest, tied, tied_second, newest))
        self.assertEqual(written[written.index(head):], head + expected)

    def test_a_draft_written_above_older_comments_is_filled_and_moved_last(self):
        self.git("config", "fusitask.account", "ana")
        older = (
            "### COMMENT-3aeb1ee2-80fb-443b-8721-b1fe1d853b12\n"
            "\n_**vitek** / 2026-11-19T09:00:00Z_\n\nOlder.\n"
        )
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Comments\n" + older)
        self.commit()
        task.write_text("# Task\n## Comments\n### COMMENT\nNewer.\n\n" + older, encoding="utf-8")
        list(sync_card_changes(self.tracker))
        self.assertRegex(
            task.read_text(encoding="utf-8"),
            "## Comments\n" + re.escape(older) + "\n### COMMENT-[0-9a-f-]{36}\n\n_\\*\\*ana\\*\\* / "
            ".*\n\nNewer.\n$",
        )

    def test_malformed_comment_records_are_parse_errors(self):
        path = "all_tasks/TASK-FOO-0001.md"
        heading = "### COMMENT-4e7bdaca-28af-4a1a-b3a9-cc7dcc430370\n"
        fields = "\n_**vitek** / 2026-11-19T09:00:00Z_\n"
        for comments, error in (
            ("Stray text\n" + heading + fields, "a ### COMMENT-<UUID> heading before comment content"),
            ("<!-- ### COMMENT-x -->\n" + heading + fields, "a ### COMMENT-<UUID> heading before comment content"),
            ("### Notes\n" + fields, "### COMMENT-<UUID>"),
            ("### COMMENT-123\n" + fields, "### COMMENT-<UUID>"),
            (heading + fields + heading + fields, "a comment ID not already used in this card"),
            (heading, "on its own line below the heading"),
            (heading + "\n_**vitek**_\n", "on its own line below the heading"),
            (heading + "{FIELD_AUTHOR}:{vitek}\n{FIELD_CREATED_AT}:{2026-11-19T09:00:00Z}\n", "on its own line below"),
            (heading + fields + "Text right below\n", "then a blank line"),
            (heading + fields.replace("09:00:00Z", "09:00:00"), "Invalid datetime"),
            (heading + fields.replace("2026-11-19", "2026-02-30"),
             r"line\(s\): 5 - 5\n_\*\*vitek\*\* / 2026-02-30T09:00:00Z_\nmismatches the pattern: day .*range"),
        ):
            with self.subTest(comments=comments):
                self.write(path, "# Task\n## Comments\n" + comments)
                with self.assertRaisesRegex(ParseError, error):
                    ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))

    def test_deleting_a_known_section_of_a_committed_card_is_a_parse_error(self):
        committed = "# Task\n## Fields\n## Description\n## Depends on\n## Sprints\n### Active\n### Backlog\n"
        task = self.write("all_tasks/TASK-FOO-0001.md", committed)
        self.commit()
        for heading in ("# Task\n", "## Description\n", "## Depends on\n", "### Backlog\n"):
            with self.subTest(heading=heading):
                task.write_text(committed.replace(heading, ""), encoding="utf-8")
                with self.assertRaisesRegex(ParseError, f"a '{heading.strip()}' heading, as in the committed card") as caught:
                    compare_card_items(*index_card_items(read_card_pairs(self.tracker)))
                self.assertIn(f"file: {task}\nline(s): none\n", str(caught.exception))
        # Epics, Completed and Comments were already missing from the committed card.
        task.write_text(committed.replace("# Task", "# Renamed task"), encoding="utf-8")
        compare_card_items(*index_card_items(read_card_pairs(self.tracker)))

    def test_parse_failure_releases_historical_worktree(self):
        task = "all_tasks/TASK-FOO-0001.md"
        self.write(task, "# A\n")
        self.commit()
        self.write(task, "# A\n## Fields\nmalformed\n")
        worktrees = self.git("worktree", "list", "--porcelain")
        with self.assertRaisesRegex(ParseError, f"working {task}") as caught:
            list(read_card_pairs(self.tracker))
        self.assertIn("malformed", str(caught.exception))
        self.assertEqual(self.git("worktree", "list", "--porcelain"), worktrees)

        self.commit()
        self.write(task, "# Fixed A\n")
        worktrees = self.git("worktree", "list", "--porcelain")
        with self.assertRaisesRegex(ParseError, f"old {task}"):
            list(read_card_pairs(self.tracker))
        self.assertEqual(self.git("worktree", "list", "--porcelain"), worktrees)

    def test_git_read_failure_reports_working_path_and_cause(self):
        task = "all_tasks/TASK-FOO-0001.md"
        self.write(task, "# New\n")
        error = GitError(["diff"], self.tracker, 128, "cannot read index\n")
        store = self.configured_store()
        with patch.object(DocumentText, "from_file", side_effect=error):
            with self.assertRaisesRegex(ValueError, f"working {task}: git diff failed in .*: cannot read index$") as caught:
                list(read_card_pairs(self.tracker, store))
        self.assertIs(caught.exception.__cause__, error)

    def test_closing_reader_early_releases_checkout(self):
        task = "all_tasks/TASK-FOO-0001.md"
        self.write(task, "# A\n")
        self.commit()
        self.write(task, "# Edited A\n")
        worktrees = self.git("worktree", "list", "--porcelain")
        pairs = read_card_pairs(self.tracker)
        try:
            _, old, _ = next(pairs)
            self.assertTrue(old.document.file_path.is_file())
        finally:
            pairs.close()
        self.assertFalse(old.document.file_path.exists())
        self.assertEqual(self.git("worktree", "list", "--porcelain"), worktrees)

    def test_compare_command_reports_versions_and_parse_errors(self):
        task = "all_tasks/TASK-FOO-0002.md"
        self.write(task, "# A\n")
        self.commit()
        edited = self.write(task, "# Edited A\n")
        self.git("add", str(edited))
        new_text = "# New\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n"
        added = self.write("all_tasks/TASK-FOO-0001.md", new_text)
        index = self.git("ls-files", "--stage")
        worktrees = self.git("worktree", "list", "--porcelain")

        def compare():
            return run_fusitask(self.repo, "--compare")

        result = compare()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["TASK-FOO-0001\tworking", "TASK-FOO-0002\told, working"])
        self.assertIn("on_field_changed entity=TASK-FOO-0001 section='Fields' field=FIELD_ASSIGNEE "
                      "old=None new=''", result.stderr)
        # Each root is written in its normalized form.
        self.assertEqual(added.read_text().splitlines()[:6:5], ["# New", "| FIELD_ID | TASK-FOO-0001 |"])
        self.assertEqual(edited.read_text().splitlines()[:6:5], ["# Edited A", "| FIELD_ID | TASK-FOO-0002 |"])
        edited.write_text("# A\n## Fields\nmalformed\n", encoding="utf-8")
        result = compare()
        # The new card's written ID row compares cleanly before the malformed card stops the run.
        self.assertEqual(result.stdout.splitlines(), ["TASK-FOO-0001\tworking"])
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"working {task}", result.stderr)
        self.assertIn("malformed", result.stderr)
        self.assertNotIn("TASK-FOO-0002", result.stdout)
        self.assertEqual(self.git("ls-files", "--stage"), index)
        self.assertEqual(self.git("worktree", "list", "--porcelain"), worktrees)

    def test_place_task_and_sprint_drafts_normalizes_the_destination(self):
        from fusitask.drafts import place_draft
        from fusitask.model.entity_ids import FileId, SprintId, TaskId
        from fusitask.model.object_storage import ObjectStorage

        storage = ObjectStorage(self.tracker)
        for id_type, prefix, fields, expected in (
            (TaskId, "TASK", "", "| FIELD_STATUS | TODO |"),
            (SprintId, "SPRINT", "| FIELD_START_TIME | 2026-01-01T09:00:00Z |\n| FIELD_DURATION | P1D |\n",
             "| FIELD_END_TIME | 2026-01-02T09:00:00Z |"),
        ):
            with self.subTest(id_type=id_type):
                source = self.write(f"{id_type.directory}/draft.md", f"# Draft\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | {prefix}-FOO-0009 |\n{fields}")
                place_draft(FileId.from_path(source.relative_to(self.tracker)), storage, lambda _: 0, id_type)
                assigned = f"{prefix}-FOO-0001"
                text = source.with_name(f"{assigned}.md").read_text(encoding="utf-8")
                self.assertIn(f"| FIELD_ID | {assigned} |", text)
                self.assertIn(expected, text)
                self.assertFalse(source.exists())

    def test_placing_drafts_fills_empty_values_and_reports_a_draft_without_an_id(self):
        from fusitask.drafts import place_drafts
        from fusitask.model.entity_ids import SprintId, TaskId

        for id_type, prefix, extra in ((TaskId, "TASK", "| FIELD_STATUS | |\n"), (SprintId, "SPRINT", "")):
            with self.subTest(id_type=id_type):
                directory = id_type.directory
                # The filename supplies the ID that the empty row leaves out.
                self.write(f"{directory}/{prefix}-FOO-0005.md", f"# Named draft\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | |\n{extra}")
                unnamed = self.write(f"{directory}/draft.md", "# Unnamed draft\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | |\n")
                with self.assertRaisesRegex(ParseError, f"Set this row to | FIELD_ID | {prefix}-<PROJECT>-0000 |") as caught:
                    list(place_drafts(self.tracker, id_type))
                self.assertIn(str(unnamed), str(caught.exception))
                text = (self.tracker / directory / f"{prefix}-FOO-0001.md").read_text(encoding="utf-8")
                self.assertIn(f"| FIELD_ID | {prefix}-FOO-0001 |\n", text)
                if id_type is TaskId:
                    self.assertIn("| FIELD_STATUS | TODO |\n", text)

    def test_a_new_epic_or_task_is_appended_to_its_project_list_once(self):
        project = self.write("projects/FOO/readme.md", "# FOO\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | PROJECT-FOO |\n| FIELD_SHORTNAME | FOO |\n"
                             "| FIELD_ASSIGNEE | |\n\n## Description\n## Epics\nCurated notes stay.\n"
                             "- [EPIC-FOO-0001](../../all_epics/EPIC-FOO-0001.md)\n## Tasks\n")
        self.write("all_epics/EPIC-FOO-0001.md", "# Listed\n")
        self.commit()
        self.write("all_epics/EPIC-FOO-0002.md", "# Second\n")
        self.write("all_tasks/TASK-FOO-0001.md", "# Task\n")
        # A project without a card has no list to add to.
        self.write("all_epics/EPIC-BAR-0001.md", "# Elsewhere\n")
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        expected = ("## Epics\nCurated notes stay.\n- [EPIC-FOO-0001](../../all_epics/EPIC-FOO-0001.md) Listed\n"
                    "- [EPIC-FOO-0002](../../all_epics/EPIC-FOO-0002.md) Second\n## Tasks\n"
                    "- [TASK-FOO-0001](../../all_tasks/TASK-FOO-0001.md)\n")
        self.assertIn(expected, project.read_text(encoding="utf-8"))

        # A new epic the user already listed is not listed twice.
        self.commit()
        project.write_text(project.read_text(encoding="utf-8").replace(
            "## Tasks\n", "- EPIC-FOO-0003 is next\n## Tasks\n"), encoding="utf-8")
        self.write("all_epics/EPIC-FOO-0003.md", "# Third\n")
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertEqual(project.read_text(encoding="utf-8").count("[EPIC-FOO-0003]"), 1)

    PROJECT = "# FOO\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_SHORTNAME | FOO |\n\n## Epics\n"

    def test_renaming_an_epic_rewrites_its_nested_row_in_its_project(self):
        for number, title in ((1, "Parent"), (2, "Child")):
            self.write(f"all_epics/EPIC-FOO-000{number}.md", f"# {title}\n")
        project = self.write("projects/FOO/readme.md", self.PROJECT + "- EPIC-FOO-0001\n  - EPIC-FOO-0002\n")
        # An epic of a project without a card has no row to rewrite.
        self.write("all_epics/EPIC-BAR-0001.md", "# Elsewhere\n")
        self.commit()
        self.write("all_epics/EPIC-FOO-0002.md", "# Renamed\n")
        self.write("all_epics/EPIC-BAR-0001.md", "# Moved\n")
        for _ in range(2):
            with self.assertLogs("fusitask.card_changes", level="INFO"):
                list(sync_card_changes(self.tracker))
            self.assertIn("## Epics\n- [EPIC-FOO-0001](../../all_epics/EPIC-FOO-0001.md) Parent\n"
                          "  - [EPIC-FOO-0002](../../all_epics/EPIC-FOO-0002.md) Renamed\n## Tasks\n",
                          project.read_text(encoding="utf-8"))

    def write_epic_tree(self, *rows, links={}):
        """Commit four epics titled Epic 1 to Epic 4 with the `links` rows by number, and a project listing `rows`."""
        for number in range(1, 5):
            self.write_epic(number, *links.get(number, ()))
        storage = ObjectStorage(self.tracker)
        for path in sorted((self.tracker / "all_epics").iterdir()):
            storage.get_object(create_id_from_path(path.relative_to(self.tracker))).write()
        self.write("projects/FOO/readme.md", self.PROJECT + "".join(f"{row}\n" for row in rows))
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "--allow-empty", "-qm", "Epic tree")

    def write_epic(self, number, *rows, title=None, project="FOO"):
        """Write an epic with the `## Linked epics` `rows`."""
        self.write(f"all_epics/EPIC-{project}-000{number}.md",
                   f"# {title or f'Epic {number}'}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ASSIGNEE | |\n\n"
                   "## Description\n## Linked epics\n" + "".join(f"- {row}\n" for row in rows) + "## Tasks\n## Comments\n")

    def sync_epic_tree(self):
        """Apply the changes twice, check that the second run changes nothing, and return the project's epic rows.

        Each row is its indentation and what follows the link's path.
        """
        written = []
        for _ in range(2):
            with self.assertLogs("fusitask.card_changes", level="INFO"):
                list(sync_card_changes(self.tracker))
            written.append({path: path.read_bytes() for path in self.tracker.rglob("*.md")})
        self.assertEqual(*written)
        self.assertEqual(validate_cards(self.tracker)[1], [])
        text = (self.tracker / "projects/FOO/readme.md").read_text(encoding="utf-8")
        section = text.partition("## Epics\n")[2].partition("## Tasks\n")[0]
        return re.sub(r"- \[EPIC-[A-Z]+-[0-9]{4}\]\([^)]*\) ", "", section).splitlines()

    CHILD = ("- EPIC-FOO-0001", "  - EPIC-FOO-0002", "    - EPIC-FOO-0003", "- EPIC-FOO-0004")
    CHILD_LINKS = {1: ("EPIC-FOO-0002",), 2: ("has parent EPIC-FOO-0001", "EPIC-FOO-0003"), 3: ("has parent EPIC-FOO-0002",)}

    def test_adding_a_parent_link_at_either_end_nests_the_row_with_its_children(self):
        links = {2: ("EPIC-FOO-0003",), 3: ("has parent EPIC-FOO-0002",)}
        for edits in ({1: ("EPIC-FOO-0002",)}, {2: ("has parent EPIC-FOO-0001", "EPIC-FOO-0003")},
                      {1: ("EPIC-FOO-0002",), 2: ("has parent EPIC-FOO-0001", "EPIC-FOO-0003")}):
            with self.subTest(edits=edits):
                self.write_epic_tree("- EPIC-FOO-0002", "  - EPIC-FOO-0003", "", "Notes stay.", "- EPIC-FOO-0001",
                                     "- EPIC-FOO-0004", links=links)
                for number, rows in edits.items():
                    self.write_epic(number, *rows)
                self.assertEqual(self.sync_epic_tree(),
                                 ["", "Notes stay.", "Epic 1", "  Epic 2", "    Epic 3", "Epic 4"])

    def test_removing_a_parent_link_at_either_end_moves_the_row_to_the_top_level(self):
        for number, rows in ((1, ()), (2, ("EPIC-FOO-0003",))):
            with self.subTest(edited=number):
                self.write_epic_tree(*self.CHILD, links=self.CHILD_LINKS)
                self.write_epic(number, *rows)
                self.assertEqual(self.sync_epic_tree(), ["Epic 1", "Epic 4", "Epic 2", "  Epic 3"])

    def test_moving_a_child_between_parents_moves_its_row_whichever_cards_are_edited(self):
        for old, new in ((2, 4), (4, 2)):
            rows = ["- EPIC-FOO-0001", "- EPIC-FOO-0002", "- EPIC-FOO-0004"]
            rows.insert(2 if old == 2 else 3, "  - EPIC-FOO-0003")
            parents = {old: (), new: ("EPIC-FOO-0003",)}
            child = {3: (f"has parent EPIC-FOO-000{new}",)}
            for edits in (parents, {old: (), **child}, {**parents, **child}):
                # Renaming epic 1 rewrites every row of the project before the other cards are compared.
                for title in ("Epic 1", "Renamed"):
                    with self.subTest(old=old, edits=edits, title=title):
                        self.write_epic_tree(*rows, links={old: ("EPIC-FOO-0003",), 3: (f"has parent EPIC-FOO-000{old}",)})
                        self.write_epic(1, title=title)
                        for number, linked in edits.items():
                            self.write_epic(number, *linked)
                        expected = [title, "Epic 2", "Epic 4"]
                        expected.insert(2 if new == 2 else 3, "  Epic 3")
                        self.assertEqual(self.sync_epic_tree(), expected)

    def test_swapping_a_parent_and_its_child_in_both_cards_swaps_their_rows(self):
        self.write_epic_tree(*self.CHILD, links=self.CHILD_LINKS)
        self.write_epic(1, "has parent EPIC-FOO-0002")
        self.write_epic(2, "EPIC-FOO-0001", "EPIC-FOO-0003")
        self.assertEqual(self.sync_epic_tree(), ["Epic 4", "Epic 2", "  Epic 3", "  Epic 1"])

    def test_new_epics_are_listed_under_their_parent_and_take_their_children(self):
        self.write_epic_tree("- EPIC-FOO-0001", "- EPIC-FOO-0002", "- EPIC-FOO-0003", "- EPIC-FOO-0004")
        self.write_epic(5, "has parent EPIC-FOO-0001", "EPIC-FOO-0002", "EPIC-FOO-0004")
        self.write_epic(6, title="No parent")
        self.write_epic(7, "has parent EPIC-FOO-0008")
        self.write_epic(8)
        self.assertEqual(self.sync_epic_tree(), ["Epic 1", "  Epic 5", "    Epic 2", "    Epic 4", "Epic 3", "No parent",
                                                 "Epic 8", "  Epic 7"])

    def test_a_parent_in_another_project_nests_the_row_only_when_it_is_listed(self):
        for listed, expected in (((), ["Epic 1", "Epic 3", "Epic 4", "Epic 2"]),
                                 (("- EPIC-BAR-0001",), ["Epic 1", "Epic 3", "Epic 4", "Elsewhere", "  Epic 2"])):
            with self.subTest(listed=listed):
                self.write_epic(1, title="Elsewhere", project="BAR")
                self.write_epic_tree("- EPIC-FOO-0001", "  - EPIC-FOO-0002", "- EPIC-FOO-0003", "- EPIC-FOO-0004", *listed,
                                     links={1: ("EPIC-FOO-0002",), 2: ("has parent EPIC-FOO-0001",)})
                self.write_epic(1)
                self.write_epic(1, "EPIC-FOO-0002", title="Elsewhere", project="BAR")
                self.assertEqual(self.sync_epic_tree(), expected)

    def test_a_row_nested_in_the_same_change_under_another_parent_is_reported(self):
        flat = ("- EPIC-FOO-0001", "- EPIC-FOO-0002", "- EPIC-FOO-0003", "- EPIC-FOO-0004")
        nested = self.PROJECT + "- EPIC-FOO-0001\n- EPIC-FOO-0003\n  - EPIC-FOO-0002\n- EPIC-FOO-0004\n"
        for links, edits, expected in (
            ({}, {1: ("EPIC-FOO-0002",)}, "a row nested under EPIC-FOO-0001, its parent in the card of EPIC-FOO-0002"),
            ({}, {2: ("has parent EPIC-FOO-0001",)}, "a row nested under EPIC-FOO-0001, its parent in the card of EPIC-FOO-0002"),
            ({1: ("EPIC-FOO-0002",), 2: ("has parent EPIC-FOO-0001",)}, {1: ()},
             "a top-level row in the card of EPIC-FOO-0002"),
        ):
            with self.subTest(links=links, edits=edits):
                self.write_epic_tree(*flat, links=links)
                for number, rows in edits.items():
                    self.write_epic(number, *rows)
                project = self.write("projects/FOO/readme.md", nested)
                with self.assertLogs("fusitask.card_changes", level="INFO"), self.assertRaises(ParseError) as caught:
                    list(sync_card_changes(self.tracker))
                self.assertIn(f"readme.md\nline(s): 11 - 11\n  - EPIC-FOO-0002\nmismatches the pattern: {expected}",
                              str(caught.exception))
                self.assertEqual(project.read_text(encoding="utf-8"), nested)

        # A card that gains another kind of link, or another child, agrees with the nested row.
        self.write_epic_tree(*flat)
        self.write("projects/FOO/readme.md", nested)
        self.write_epic(2, "blocks EPIC-FOO-0004")
        self.write_epic(4, "EPIC-FOO-0001")
        self.assertEqual(self.sync_epic_tree(), ["Epic 3", "  Epic 2", "Epic 4", "  Epic 1"])
        self.assertEqual(self.linked_epics(), {1: ["has parent 4"], 2: ["blocks 4", "has parent 3"], 3: ["2"],
                                               4: ["1", "is blocked by 2"]})

    def test_the_checker_reports_a_project_row_that_disagrees_with_the_epic_cards_once_at_the_row(self):
        parent = {1: ("EPIC-FOO-0002",), 2: ("has parent EPIC-FOO-0001",)}
        under_one = "a row nested under EPIC-FOO-0001, the parent of EPIC-FOO-0002"
        for case, rows, links, line, expected in (
            ("at the top level", ("- EPIC-FOO-0001", "- EPIC-FOO-0002", "- EPIC-FOO-0003"), parent, 10, under_one),
            ("under another parent", ("- EPIC-FOO-0001", "- EPIC-FOO-0003", "  - EPIC-FOO-0002"), parent, 11, under_one),
            ("nested without a link", ("- EPIC-FOO-0001", "  - EPIC-FOO-0002", "- EPIC-FOO-0003"), {}, 10,
             "a top-level row, as the project lists no parent of EPIC-FOO-0002"),
        ):
            with self.subTest(case=case):
                self.write_epic_tree(*rows, links=links)
                diagnostic, = validate_cards(self.tracker)[1]
                self.assertIn(f"readme.md\nline(s): {line} - {line}\n{rows[line - 9]}\n"
                              f"mismatches the pattern: {expected}", diagnostic)

    def test_the_checker_passes_an_unlisted_parent_another_projects_row_and_rows_of_unread_cards(self):
        self.write_epic(1, "EPIC-FOO-0002", title="Elsewhere", project="BAR")
        self.write_epic(2, title="Free", project="BAR")
        self.write_epic_tree("- EPIC-FOO-0001", "  - EPIC-BAR-0002", "- EPIC-FOO-0002", "- EPIC-FOO-0003",
                             links={2: ("has parent EPIC-BAR-0001",)})
        self.assertEqual(validate_cards(self.tracker)[1], [])

        # A broken parent card is reported once, without its child's row.
        self.write_epic_tree(*self.CHILD, links=self.CHILD_LINKS)
        self.write("all_epics/EPIC-FOO-0001.md", "# Epic 1\n## Linked epics\n- no link\n")
        diagnostic, = validate_cards(self.tracker)[1]
        self.assertIn("EPIC-FOO-0001.md", diagnostic)

    def linked_epics(self):
        """Return the `## Linked epics` rows of each FOO epic that has any, with links as the number of the epic."""
        storage = ObjectStorage(self.tracker)
        epics = {path.stem: storage.get_object(create_id_from_path(path.relative_to(self.tracker)))
                 for path in sorted((self.tracker / "all_epics").glob("EPIC-FOO-*.md"))}
        return {int(name[-4:]): [f"{link.how or ''} {int(link.label.id[-4:])}".strip() for link in epic.linked_epics]
                for name, epic in epics.items() if epic.linked_epics}

    def edit_epic_rows(self, *rows):
        """Replace the rows under the project's `## Epics`."""
        self.write("projects/FOO/readme.md", self.PROJECT + "".join(f"{row}\n" for row in rows))

    def test_moving_project_rows_writes_the_parent_links_of_both_cards(self):
        one, two, three, four = (f"- EPIC-FOO-000{number}" for number in range(1, 5))
        flat, nested = (one, two, three, four), (one, f"  {two}", f"    {three}", four)
        links = {1: ["2"], 2: ["has parent 1", "3"], 3: ["has parent 2"]}
        for case, before, after, expected in (
            ("nest", flat, nested, {1: ["2"], 2: ["has parent 1", "3"], 3: ["has parent 2"]}),
            ("move to the top level", nested, (one, two, f"  {three}", four), {2: ["3"], 3: ["has parent 2"]}),
            ("move with children", nested, (one, four, f"  {two}", f"    {three}"),
             {2: ["has parent 4", "3"], 3: ["has parent 2"], 4: ["2"]}),
            ("swap", nested, (two, f"  {three}", f"  {one}", four), {1: ["has parent 2"], 2: ["3", "1"], 3: ["has parent 2"]}),
            ("reverse a chain", nested, (three, f"  {two}", f"    {one}", four),
             {1: ["has parent 2"], 2: ["has parent 3", "1"], 3: ["2"]}),
            ("remove the parent's row", nested, (two, f"  {three}", four), links),
            ("remove a row between", nested, (one, f"  {three}", four), {1: ["2", "3"], 2: ["has parent 1"], 3: ["has parent 1"]}),
            ("reorder", (*nested, "  - Later"), ("Notes.", "", four, one, f"  {two}", f"    {three}"), links),
        ):
            with self.subTest(case=case):
                self.write_epic_tree(*before, links={} if before == flat else self.CHILD_LINKS)
                self.edit_epic_rows(*after)
                rows = [re.sub("- EPIC-FOO-000", "Epic ", row) for row in after]
                self.assertEqual(self.sync_epic_tree(), rows)
                self.assertEqual(self.linked_epics(), expected)

    def test_a_project_row_can_make_the_same_change_as_the_cards_or_nest_a_new_epic(self):
        nested = ("- EPIC-FOO-0001", "  - EPIC-FOO-0002", "- EPIC-FOO-0003", "- EPIC-FOO-0004")
        for edits in ({1: ("EPIC-FOO-0002",)}, {2: ("has parent EPIC-FOO-0001",)}):
            with self.subTest(edits=edits):
                self.write_epic_tree(*(row.strip() for row in nested))
                self.edit_epic_rows(*nested)
                for number, rows in edits.items():
                    self.write_epic(number, *rows)
                self.assertEqual(self.sync_epic_tree(), ["Epic 1", "  Epic 2", "Epic 3", "Epic 4"])
                self.assertEqual(self.linked_epics(), {1: ["2"], 2: ["has parent 1"]})

        self.write_epic_tree(*nested, links={1: ("EPIC-FOO-0002",), 2: ("has parent EPIC-FOO-0001",)})
        self.write_epic(5)
        self.edit_epic_rows(*nested[:2], "    - EPIC-FOO-0005", *nested[2:])
        self.assertEqual(self.sync_epic_tree(), ["Epic 1", "  Epic 2", "    Epic 5", "Epic 3", "Epic 4"])
        self.assertEqual(self.linked_epics(), {1: ["2"], 2: ["has parent 1", "5"], 5: ["has parent 2"]})

    def test_only_rows_of_the_projects_own_epics_set_a_parent(self):
        self.write_epic(1, title="Elsewhere", project="BAR")
        flat = ("- EPIC-FOO-0001", "- EPIC-FOO-0002", "- EPIC-FOO-0003", "- EPIC-FOO-0004", "- EPIC-BAR-0001")
        self.write_epic_tree(*flat)
        self.edit_epic_rows(flat[0], f"  {flat[4]}", f"    {flat[1]}", *flat[2:4])
        self.assertEqual(self.sync_epic_tree(), ["Epic 1", "  Elsewhere", "    Epic 2", "Epic 3", "Epic 4"])
        self.assertEqual(self.linked_epics(), {2: ["has parent 1"]})
        self.assertIn("- has parent [EPIC-BAR-0001]", (self.tracker / "all_epics/EPIC-FOO-0002.md").read_text(encoding="utf-8"))
        self.assertIn("## Linked epics\n- [EPIC-FOO-0002](EPIC-FOO-0002.md)\n## Tasks\n",
                      (self.tracker / "all_epics/EPIC-BAR-0001.md").read_text(encoding="utf-8"))

    def test_a_moved_project_row_that_disagrees_with_the_cards_is_reported(self):
        flat = ("- EPIC-FOO-0001", "- EPIC-FOO-0002", "- EPIC-FOO-0003", "- EPIC-FOO-0004")
        under_three = (flat[0], flat[2], f"  {flat[1]}", flat[3])
        for links, expected in (
            # The committed list does not show this parent.
            ({1: ("EPIC-FOO-0002",), 2: ("has parent EPIC-FOO-0001",)},
             "a row nested under EPIC-FOO-0001, its parent in the card of EPIC-FOO-0002"),
            ({2: ("blocks EPIC-FOO-0003",), 3: ("is blocked by EPIC-FOO-0002",)},
             "a parent without another link to EPIC-FOO-0002 under ## Linked epics"),
            ({2: ("EPIC-FOO-0003",), 3: ("has parent EPIC-FOO-0002",)},
             "a parent without another link to EPIC-FOO-0002 under ## Linked epics"),
        ):
            with self.subTest(links=links):
                self.write_epic_tree(*flat, links=links)
                self.edit_epic_rows(*under_three)
                before = {path: path.read_bytes() for path in self.tracker.rglob("*.md")}
                with self.assertRaises(ParseError) as caught:
                    list(sync_card_changes(self.tracker))
                self.assertIn(f"readme.md\nline(s): 11 - 11\n  - EPIC-FOO-0002\nmismatches the pattern: {expected}",
                              str(caught.exception))
                self.assertEqual({path: path.read_bytes() for path in self.tracker.rglob("*.md")}, before)

    def test_a_moved_project_row_that_closes_a_cycle_through_another_project_is_reported(self):
        # Epic 3's parent is EPIC-BAR-0001, whose parent is epic 2.
        self.write_epic(1, "EPIC-FOO-0003", "has parent EPIC-FOO-0002", title="Elsewhere", project="BAR")
        self.write_epic_tree("- EPIC-FOO-0001", "- EPIC-FOO-0002", "- EPIC-FOO-0003", "- EPIC-FOO-0004",
                             links={2: ("EPIC-BAR-0001",), 3: ("has parent EPIC-BAR-0001",)})
        self.edit_epic_rows("- EPIC-FOO-0001", "- EPIC-FOO-0003", "  - EPIC-FOO-0002", "- EPIC-FOO-0004")
        before = {path: path.read_bytes() for path in self.tracker.rglob("*.md")}
        with self.assertRaises(ParseError) as caught:
            list(sync_card_changes(self.tracker))
        self.assertIn("readme.md\nline(s): 11 - 11\n  - EPIC-FOO-0002\nmismatches the pattern: "
                      "an epic tree without a cycle, but EPIC-FOO-0002 is above EPIC-FOO-0003", str(caught.exception))
        self.assertEqual({path: path.read_bytes() for path in self.tracker.rglob("*.md")}, before)

    def test_a_row_indented_other_than_where_markdown_nests_it_is_reported(self):
        nested = ("- EPIC-FOO-0001", "  - EPIC-FOO-0002", "- EPIC-FOO-0003", "- EPIC-FOO-0004")
        links = {1: ("EPIC-FOO-0002",), 2: ("has parent EPIC-FOO-0001",)}
        for case, rows, line, expected in (
            ("after an unindented note", ("- EPIC-FOO-0001", "", "A note", "", "  - EPIC-FOO-0002"), 13, 0),
            ("four spaces", ("- EPIC-FOO-0001", "    - EPIC-FOO-0002"), 10, 2),
        ):
            with self.subTest(case=case):
                self.write_epic_tree(*nested, links=links)
                self.edit_epic_rows(*rows, "- EPIC-FOO-0003", "- EPIC-FOO-0004")
                before = {path: path.read_bytes() for path in self.tracker.rglob("*.md")}
                with self.assertRaises(ParseError) as caught:
                    list(sync_card_changes(self.tracker))
                self.assertIn(f"readme.md\nline(s): {line} - {line}\n{rows[line - 9]}\nmismatches the pattern: "
                              f"{expected} spaces before the row, as Markdown nests it", str(caught.exception))
                self.assertEqual({path: path.read_bytes() for path in self.tracker.rglob("*.md")}, before)

    def test_notes_indented_to_their_rows_keep_the_nesting(self):
        links = {1: ("EPIC-FOO-0002",), 2: ("has parent EPIC-FOO-0001",)}
        for case, rows in (
            ("indented note", ("- EPIC-FOO-0001", "", "  A note", "", "  - EPIC-FOO-0002")),
            ("note directly below", ("- EPIC-FOO-0001", "A note", "  - EPIC-FOO-0002")),
            ("note after the nested rows", ("- EPIC-FOO-0001", "  - EPIC-FOO-0002", "", "A note", "")),
            ("under an item without an epic", ("- EPIC-FOO-0001", "  - Later", "    - EPIC-FOO-0002")),
            # A row moved under a numbered row starts at its text, as `place()` writes it.
            ("under a numbered row", ("1. EPIC-FOO-0001", "   - EPIC-FOO-0002")),
        ):
            with self.subTest(case=case):
                self.write_epic_tree("- EPIC-FOO-0001", "  - EPIC-FOO-0002", "- EPIC-FOO-0003", "- EPIC-FOO-0004",
                                     links=links)
                self.edit_epic_rows(*rows, "- EPIC-FOO-0003", "- EPIC-FOO-0004")
                list(sync_card_changes(self.tracker))
                self.assertEqual(validate_cards(self.tracker)[1], [])
                self.assertEqual(self.linked_epics(), {1: ["2"], 2: ["has parent 1"]})

    def test_a_repeated_epic_row_is_reported_and_can_be_removed_from_a_committed_project(self):
        self.write("all_epics/EPIC-FOO-0001.md", "# Epic\n")
        project = self.write("projects/FOO/readme.md", self.PROJECT + "- EPIC-FOO-0001\n- Later\n  - EPIC-FOO-0001\n")
        self.commit()
        _, diagnostics = validate_cards(self.tracker)
        self.assertEqual(len(diagnostics), 1, diagnostics)
        self.assertIn("readme.md\nline(s): 11 - 11\n  - EPIC-FOO-0001\nmismatches the pattern: one row for EPIC-FOO-0001",
                      diagnostics[0])
        project.write_text(self.PROJECT + "- EPIC-FOO-0001\n- Later\n", encoding="utf-8")
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertEqual(validate_cards(self.tracker)[1], [])

    def test_the_checker_reports_project_epic_rows_with_a_missing_card_or_a_wrong_path(self):
        self.write("all_epics/EPIC-FOO-0001.md", "# Epic\n")
        self.write("projects/FOO/readme.md", self.PROJECT + "- [EPIC-FOO-0001](../../all_epics/EPIC-FOO-0002.md)\n"
                   "  - EPIC-FOO-0009\n")
        _, diagnostics = validate_cards(self.tracker)
        self.assertEqual(len(diagnostics), 2, diagnostics)
        self.assertIn("a link path to all_epics/EPIC-FOO-0001.md", diagnostics[0])
        self.assertIn("line(s): 10 - 10\n  - EPIC-FOO-0009\n", diagnostics[1])
        self.assertIn("an existing card all_epics/EPIC-FOO-0009.md", diagnostics[1])

    def test_a_new_sprint_joins_the_project_list_for_its_state_unless_listed(self):
        lists = self.tracker / "projects/FOO/sprints"
        self.write("projects/FOO/readme.md", "# FOO\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_SHORTNAME | FOO |\n")
        sprint = "# {}\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_STATE | OPEN |\n"
        self.write("all_sprints/SPRINT-FOO-0001.md", sprint.format("First"))
        self.write("projects/FOO/sprints/backlog.md",
                   "# Backlog\n- [SPRINT-FOO-0001](../../../all_sprints/SPRINT-FOO-0001.md) First [OPEN]\n")
        self.write("projects/FOO/sprints/active.md", "# Active\n")
        self.write("projects/FOO/sprints/completed.md", "# Completed\n")
        self.commit()
        self.write("all_sprints/SPRINT-FOO-0002.md", sprint.format("Second"))
        # A sprint the user listed in the same change keeps its row and place.
        self.write("all_sprints/SPRINT-FOO-0003.md", sprint.format("Third"))
        (lists / "active.md").write_text("# Active\n- SPRINT-FOO-0003\n", encoding="utf-8")
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        self.assertEqual((lists / "backlog.md").read_text(encoding="utf-8"),
                         "# Backlog\n- [SPRINT-FOO-0001](../../../all_sprints/SPRINT-FOO-0001.md) First [OPEN]\n"
                         "- [SPRINT-FOO-0002](../../../all_sprints/SPRINT-FOO-0002.md) Second [OPEN]\n")
        self.assertEqual((lists / "active.md").read_text(encoding="utf-8"),
                         "# Active\n- [SPRINT-FOO-0003](../../../all_sprints/SPRINT-FOO-0003.md) Third [RUNNING]\n")
        self.assertEqual(validate_cards(self.tracker)[1], [])

    def test_task_and_sprint_drafts_take_a_0000_placeholder_but_need_a_number(self):
        from fusitask.drafts import place_drafts
        from fusitask.model.entity_ids import SprintId, TaskId

        self.write("all_tasks/TASK-FOO-0001.md", "# Existing\n")
        self.commit()
        task = self.write("all_tasks/task.md", "# Task\r\n## Fields\r\n\r\n| Name | Value |\r\n| --- | --- |\r\n| field_id | task-foo-0000 |\r\n\r\n## Description\r\nKept.\r\n")
        sprint = self.write("all_sprints/sprint.md", "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | SPRINT-FOO-0000 |\n")
        self.assertEqual(list(place_drafts(self.tracker, TaskId)), [("task.md", "TASK-FOO-0002.md")])
        self.assertEqual(list(place_drafts(self.tracker, SprintId)), [("sprint.md", "SPRINT-FOO-0001.md")])
        text = task.with_name("TASK-FOO-0002.md").read_bytes().decode("utf-8")
        self.assertIn("| FIELD_ID | TASK-FOO-0002 |\r\n", text)
        self.assertIn("## Description\r\nKept.\r\n", text)
        self.assertIn("| FIELD_ID | SPRINT-FOO-0001 |", sprint.with_name("SPRINT-FOO-0001.md").read_text(encoding="utf-8"))

        # The placeholder needs the number 0000. A row without a number is not one.
        unnumbered = self.write("all_tasks/other.md", "# Other\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO |\n")
        with self.assertRaisesRegex(ParseError, "TASK-<PROJECT>-0000"):
            list(place_drafts(self.tracker, TaskId))
        self.assertEqual(unnumbered.read_text(encoding="utf-8"), "# Other\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO |\n")

    def test_cards_with_a_0000_placeholder_load_under_the_id_of_their_filename(self):
        for path in ("all_epics/EPIC-FOO-0005.md", "all_tasks/TASK-FOO-0005.md", "all_sprints/SPRINT-FOO-0005.md"):
            with self.subTest(path=path):
                card_id = Path(path).stem
                self.write(path, "# Card\n## Fields\n\n| Name | Value |\n| --- | --- |\n"
                                 f"| FIELD_ID | {card_id[:-4]}0000 |\n")
                entity = ObjectStorage(self.tracker).get_object(create_id_from_path(Path(path)))
                self.assertEqual(entity.id.id, card_id)
                self.assertEqual(entity.field_id.entity_id.id, card_id)

    def test_epic_drafts_take_the_project_of_a_0000_placeholder(self):
        from fusitask.drafts import place_drafts
        from fusitask.model.entity_ids import EpicId

        self.write("all_epics/EPIC-FOO-0001.md", "# Existing\n")
        self.commit()
        epic = self.write("all_epics/EPIC-BAR-0007.md",
                          "# Epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0000 |\n")
        self.assertEqual(list(place_drafts(self.tracker, EpicId)), [("EPIC-BAR-0007.md", "EPIC-FOO-0002.md")])
        self.assertIn("| FIELD_ID | EPIC-FOO-0002 |", epic.with_name("EPIC-FOO-0002.md").read_text(encoding="utf-8"))

    def test_placement_stops_at_a_bad_draft_id_with_a_row_to_copy(self):
        from fusitask.drafts import place_drafts
        from fusitask.model.entity_ids import EpicId, TaskId

        epic = self.write("all_epics/epic.md", "# Epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | {{EPIC_ID}} |\n")
        with self.assertRaises(ParseError) as caught:
            list(place_drafts(self.tracker, EpicId))
        self.assertIn(f"file: {epic}\nline(s): 6 - 6\n| FIELD_ID | {{{{EPIC_ID}}}} |\n", str(caught.exception))
        self.assertTrue(str(caught.exception).endswith(
            "\nSet this row to | FIELD_ID | EPIC-<PROJECT>-0000 |, replacing <PROJECT> with the project code. "
            "Placement assigns the next free number. If there is no project yet, create one with create-project.py."))
        self.assertNotIn("mismatches the pattern", str(caught.exception))
        self.assertTrue(epic.exists())

        # A valid filename does not override a bad row, such as another entity's ID.
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0001 |\n")
        with self.assertRaisesRegex(ParseError, r"Set this row to \| FIELD_ID \| TASK-<PROJECT>-0000 \|, replacing "
                                                r"<PROJECT> with the project code\. Placement assigns"):
            list(place_drafts(self.tracker, TaskId))
        self.assertEqual(task.read_text(encoding="utf-8"), "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0001 |\n")

    def test_compare_lands_empty_ids_and_refuses_mismatched_ids_and_unplaced_drafts(self):
        self.write("all_tasks/.gitkeep", "")
        self.commit()
        card = self.write("all_tasks/TASK-FOO-0005.md", "# Five\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | |\n| FIELD_STATUS | |\n")
        with self.assertLogs("fusitask.card_changes", level="INFO"):
            list(sync_card_changes(self.tracker))
        text = card.read_text(encoding="utf-8")
        self.assertIn("| FIELD_ID | TASK-FOO-0005 |\n| FIELD_ASSIGNEE | |\n| FIELD_STATUS | TODO |\n", text)
        self.commit()

        mismatched = self.write("all_tasks/TASK-FOO-0006.md", "# Six\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-BAR-0099 |\n")
        with self.assertLogs("fusitask.card_changes", level="INFO"), \
                self.assertRaisesRegex(ParseError, "TASK-FOO-0006 from the filename") as caught:
            list(sync_card_changes(self.tracker))
        self.assertIn("--place-files", str(caught.exception))
        self.assertIn("| FIELD_ID | TASK-BAR-0099 |", mismatched.read_text(encoding="utf-8"))
        mismatched.unlink()

        self.write("all_tasks/my-task.md", "# Draft\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n")
        with self.assertRaisesRegex(ValueError, "working all_tasks/my-task.md: .*--place-files"):
            list(sync_card_changes(self.tracker))

    def test_place_epics_above_each_project_maximum_first(self):
        from fusitask.drafts import place_drafts
        from fusitask.model.entity_ids import EpicId

        self.write("archive/all_epics/readme.md", "## EPIC-FOO-0007\n")
        self.write("all_epics/EPIC-BAR-0002.md", "# Existing\n")
        self.commit()
        for project, numbers in (("FOO", (3, 7, 8, 11, 0)), ("BAR", (1, 3))):
            for number in numbers:
                self.write(f"all_epics/EPIC-{project}-{number:04d}.md", f"# Draft {number}\n")

        self.assertIn(("EPIC-FOO-0011.md", "EPIC-FOO-0009.md"), list(place_drafts(self.tracker, EpicId)))
        for project, expected in (("FOO", {8: 8, 9: 11, 10: 3, 11: 7, 12: 0}), ("BAR", {3: 3, 4: 1})):
            for assigned, original in expected.items():
                path = self.tracker / f"all_epics/EPIC-{project}-{assigned:04d}.md"
                self.assertEqual(path.read_text().splitlines()[0], f"# Draft {original}")

        self.assertEqual(list(place_drafts(self.tracker, EpicId)), [])

    def test_the_command_without_options_reports_every_broken_card_and_writes_the_others(self):
        unnamed = "# Draft\n"
        broken = "# Broken\n## Depends on\n- blocks the second task\n"
        misnamed = self.write("all_epics/my-epic.md", unnamed)
        first = self.write("all_tasks/TASK-FOO-0001.md", broken)
        # Reading this card succeeds; writing it fails because the linked task is missing.
        second = self.write("all_tasks/TASK-FOO-0002.md", "# Second\n## Depends on\n- blocks TASK-FOO-0009\n")
        valid = self.write("all_tasks/TASK-FOO-0003.md", "# Valid\n")
        before = second.read_bytes()
        result = run_fusitask(self.repo)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("all_epics/my-epic.md: Invalid entity path", result.stderr)
        self.assertRegex(result.stderr, r"all_tasks/TASK-FOO-0001\.md \(TASK-FOO-0001\): \nfile: .*\nline\(s\): 3 - 3\n- blocks the second task\n")
        self.assertRegex(result.stderr, r"all_tasks/TASK-FOO-0002\.md \(TASK-FOO-0002\): (.|\n)*TASK-FOO-0009")
        self.assertIn("Loaded 1/4 entities.", result.stderr)
        self.assertEqual((misnamed.read_text(encoding="utf-8"), first.read_text(encoding="utf-8")), (unnamed, broken))
        self.assertEqual(second.read_bytes(), before)
        self.assertIn("| FIELD_ID | TASK-FOO-0003 |", valid.read_text(encoding="utf-8"))

        for path in (misnamed, first, second):
            path.unlink()
        result = run_fusitask(self.repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Loaded 1/1 entities.", result.stderr)

    def test_checking_more_cards_starts_no_more_git_processes(self):
        started = []
        for count in (10, 40):
            for number in range(1, count + 1):
                self.write(f"all_tasks/TASK-FOO-{number:04d}.md", "# Task\n")
            self.commit()
            with patch("fusitask.git.subprocess.run", wraps=subprocess.run) as run:
                self.assertEqual(validate_cards(self.tracker), (count, []))
            started.append(run.call_count)
        self.assertEqual(started[0], started[1])

    def test_a_card_rewritten_by_an_earlier_card_has_its_new_lines_marked(self):
        epic = self.write("all_epics/EPIC-FOO-0001.md", "# Epic\n")
        task = self.write("all_tasks/TASK-FOO-0001.md", "# Task\n")
        storage = ObjectStorage(self.tracker)
        for card in (epic, task):
            storage.get_object(create_id_from_path(card.relative_to(self.tracker))).write()
        self.commit()
        epic.write_text(epic.read_text(encoding="utf-8").replace("## Tasks\n", "## Tasks\n- TASK-FOO-0001\n"),
                        encoding="utf-8")
        task.write_text(task.read_text(encoding="utf-8").replace("# Task\n", "# Task\nProse.\n"), encoding="utf-8")
        marked = [link.original.changed_lines for identifier, _, working in sync_card_changes(self.tracker)
                  if identifier.id == "TASK-FOO-0001" for link in working.document.epic_section.parsed_links]
        row = task.read_text(encoding="utf-8").splitlines().index("- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)") + 1
        self.assertEqual(marked, [{row}])

    def test_placed_drafts_and_migrated_tasks_have_their_new_lines_marked(self):
        header = "## Fields\n\n| Name | Value |\n| --- | --- |\n"
        migrated = self.write("all_tasks/TASK-FOO-0001.md", f"# Task\n{header}| FIELD_STATUS | TODO |\n")
        self.commit()
        storage = ObjectStorage(self.tracker)
        self.assertEqual(storage.changed_lines(migrated), set())
        migrate_workflow(storage, {"TODO": "DONE"})
        self.assertEqual(storage.changed_lines(migrated), {6})

        draft = self.write("all_tasks/draft.md", f"# Draft\n{header}| FIELD_ID | TASK-FOO-0000 |\n")
        self.assertEqual(storage.changed_lines(draft), set())
        placed = place_draft(FileId.from_path(Path("all_tasks/draft.md")), storage, lambda _: 1, TaskId)
        self.assertIsNone(storage.changed_lines(draft.with_name(placed.filename)))

    def test_the_command_prints_the_calls_that_read_a_broken_card_after_its_error(self):
        self.write("all_tasks/TASK-FOO-0001.md", "# Broken\n## Depends on\n- blocks the second task\n")
        for args in ((), ("--compare",)):
            with self.subTest(args=args):
                result = run_fusitask(self.repo, *args)
                self.assertEqual(result.returncode, 1)
                self.assertRegex(result.stderr, r"- blocks the second task\nmismatches the pattern: .*\n"
                                                r"stack: .* -> TaskCard\.__init__ -> .*TaskLink\._init_task_link\n")

    def test_the_check_prints_text_outside_the_system_code_page(self):
        self.write("all_tasks/TASK-FOO-0001.md", "# Задача\n## Depends on\n- блокирует вторую\n")
        with patch.dict(os.environ, {"PYTHONIOENCODING": "cp1252"}):
            result = run_fusitask(self.repo, "--check")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("- блокирует вторую\nmismatches the pattern: ", result.stdout)

    def test_the_command_without_options_writes_current_sprint_titles_in_the_project_lists(self):
        self.write("all_sprints/SPRINT-FOO-0001.md", "# New title\n")
        self.write("projects/FOO/readme.md",
                   "# FOO\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_SHORTNAME | FOO |\n")
        backlog = self.write("projects/FOO/sprints/backlog.md", "# Backlog\n- SPRINT-FOO-0001 Old title\n")
        result = run_fusitask(self.repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Loaded 3/3 entities.", result.stderr)
        self.assertEqual(backlog.read_text(encoding="utf-8"),
                         "# Backlog\n- [SPRINT-FOO-0001](../../../all_sprints/SPRINT-FOO-0001.md) New title [OPEN]\n")

    def test_place_files_command_prompts_then_allocates_and_renames(self):
        def place():
            return run_fusitask(self.repo, "--place-files")

        existing = self.write("all_epics/EPIC-FOO-0003.md", "# Existing epic\n")
        removed = self.write("all_epics/EPIC-FOO-0099.md", "# Former epic\n")
        tracked = self.write("all_epics/0-tracked.txt", "Tracked invalid draft.\n")
        archive = self.write("archive/all_epics/readme.md", "# Archived epics\n\n## EPIC-FOO-0007\n")
        self.write("all_tasks/TASK-FOO-0001.md", "# Referenced task\n")
        self.write("archive/projects/FOO/sprints/readme.md", "## SPRINT-FOO-0004\n")
        self.write(".gitignore", "all_epics/0-ignored.txt\n")
        self.commit()
        removed.unlink()
        # A staged draft is placed like an untracked one.
        staged = self.write("all_tasks/0-staged.txt", "# Staged task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0001 |\n")
        self.git("add", str(staged))
        ignored = self.write("all_epics/0-ignored.txt", "Ignored invalid draft.\n")
        ready = self.write("all_epics/b-ready", "# Ready\n## Fields\n\n| Name | Value |\n| --- | --- |\n| field_id | EPIC-FOO-0000 |\n")
        self.declare_fields("epic", FIELD_CUSTOM={"type": "string", "required": False})
        explicit = self.write("all_epics/c-explicit.txt", "Draft prose.\n\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-BAR-0020 |\n| FIELD_CUSTOM | kept |\n")
        pending = self.write("all_epics/a-draft.txt", "# Epic draft\n```markdown\n#Fields\n| field_id | EPIC-FOO-0000 |\n```\n")
        original_names = sorted(path.name for path in existing.parent.iterdir())
        archive_text = archive.read_text(encoding="utf-8")
        archive.write_text(archive_text + "\n## EPIC-FOO-invalid\n", encoding="utf-8")

        result = place()
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(pending), result.stderr)
        self.assertIn("Add the row | FIELD_ID | EPIC-<PROJECT>-0000 | to the table under ## Fields, replacing <PROJECT> with "
                      "the project code. Placement assigns the next free number. If there is no project yet, create one with "
                      "create-project.py.", result.stderr)
        self.assertEqual(sorted(path.name for path in existing.parent.iterdir()), original_names)
        archive.write_text(archive_text, encoding="utf-8")

        draft = "# Epic draft\r\n\r\n## Fields\r\n\r\n| Name | Value |\r\n| --- | --- |\r\n| field_id | EPIC-FOO-0000 |\r\n\r\n## Description\r\nKeep this.\r\n"
        invalid = draft + "## Tasks\r\nmissing task ID\r\n"
        pending.write_bytes(invalid.encode("utf-8"))
        result = place()
        self.assertEqual(result.returncode, 1)
        self.assertIn("a task ID such as TASK-FOO-0001", result.stderr)
        self.assertEqual(pending.read_bytes(), invalid.encode("utf-8"))
        self.assertTrue(ready.exists())
        self.assertTrue(explicit.exists())

        pending.write_bytes((draft + "## Tasks\r\nTASK-FOO-0001\r\n").encode("utf-8"))
        task = self.write("all_tasks/new-task.md", "# Task\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | TASK-FOO-0009 |\n")
        sprint = self.write("all_sprints/new-sprint.md", "# Sprint\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | SPRINT-FOO-0009 |\n")
        result = place()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("a-draft.txt -> EPIC-FOO-0008.md", result.stdout)
        self.assertIn("b-ready -> EPIC-FOO-0009.md", result.stdout)
        self.assertIn("c-explicit.txt -> EPIC-BAR-0001.md", result.stdout)
        for source_path, assigned in ((staged, "TASK-FOO-0002"), (task, "TASK-FOO-0003"), (sprint, "SPRINT-FOO-0005")):
            self.assertFalse(source_path.exists())
            self.assertIn(f"| FIELD_ID | {assigned} |", source_path.with_name(f"{assigned}.md").read_text(encoding="utf-8"))
        self.assertFalse(any(path.exists() for path in (pending, ready, explicit)))
        self.assertEqual(existing.read_bytes(), b"# Existing epic\n")
        self.assertEqual(tracked.read_bytes(), b"Tracked invalid draft.\n")
        self.assertEqual(ignored.read_bytes(), b"Ignored invalid draft.\n")
        self.assertEqual(
            (existing.parent / "EPIC-FOO-0008.md").read_text(encoding="utf-8"),
            "# Epic draft\n\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0008 |\n| FIELD_ASSIGNEE | |\n\n"
            "## Description\nKeep this.\n## Linked epics\n## Tasks\n"
            "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Referenced task\n## Comments\n",
        )
        explicit_text = (existing.parent / "EPIC-BAR-0001.md").read_text(encoding="utf-8")
        self.assertIn("| FIELD_ID | EPIC-BAR-0001 |", explicit_text)
        self.assertIn("Draft prose.", explicit_text)
        self.assertIn("| FIELD_CUSTOM | kept |", explicit_text)
        self.assertEqual(place().stdout, "")

        mixed = self.write("all_epics/ePiC-cAsE-0001.MD", "# First case epic\n")
        self.git("add", str(mixed))
        self.write("all_epics/a-second.txt", "# Second case epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-CASE-0000 |\n")
        result = place()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ePiC-cAsE-0001.MD -> EPIC-CASE-0001.md", result.stdout)
        self.assertIn("a-second.txt -> EPIC-CASE-0002.md", result.stdout)
        self.assertNotIn(mixed.name, [path.name for path in mixed.parent.iterdir()])
        self.assertIn("# First case epic", mixed.with_name("EPIC-CASE-0001.md").read_text())
        # Git takes the new spelling of the staged name, also where the file system ignores case.
        self.git("add", "-A", "task-tracking/all_epics")
        self.assertIn("EPIC-CASE-0001.md", self.git("ls-files", "task-tracking/all_epics"))
        self.assertNotIn(mixed.name, self.git("ls-files", "task-tracking/all_epics"))

        canonical = self.write("all_epics/EPIC-UNKNOWN-0001.md", "# Invalid epic\n## Fields\ninvalid\n")
        result = place()
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(canonical), result.stderr)
        self.assertIn("invalid", result.stderr)
        canonical.write_text(
            "# Epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-UNKNOWN-0001 |\n| FIELD_ASSIGNEE | not a user |\n",
            encoding="utf-8",
        )
        result = place()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Invalid UserId", result.stderr)
        canonical.write_text("# Epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-UNKNOWN-0001 |\n", encoding="utf-8")

        duplicate = self.write("all_epics/duplicate.txt", "# Duplicate\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0003 |\n")
        result = place()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("duplicate.txt -> EPIC-FOO-0010.md", result.stdout)
        self.assertFalse(duplicate.exists())
        self.assertEqual(existing.read_bytes(), b"# Existing epic\n")

        self.commit()
        result = place()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

        first = self.write("all_epics/d-next.txt", "# Next epic\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0000 |\n")
        last = self.write("all_epics/z-missing.txt", "# Missing ID\n")
        result = place()
        self.assertEqual(result.returncode, 1)
        self.assertIn("d-next.txt -> EPIC-FOO-0011.md", result.stdout)
        self.assertIn(str(last), result.stderr)
        self.assertFalse(first.exists())
        self.assertTrue(last.exists())

        last.write_text("# Last draft\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-FOO-0000 |\n", encoding="utf-8")
        collision = self.write("all_epics/epic-foo-0012.MD", "# Conflicting filename\n")
        self.git("add", str(collision))
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "Collision")
        result = place()
        self.assertEqual(result.returncode, 1)
        self.assertIn("EPIC-FOO-0012 is already in use", result.stderr)
        self.assertTrue(last.exists())
        self.assertFalse((existing.parent / "EPIC-FOO-0013.md").exists())

        self.write("all_epics/0-invalid.txt", "# Missing ID\n")
        placeholder = self.write("all_epics/EPIC-A-0000.md", "# Placeholder index\n## Fields\ninvalid\n")
        lower = self.write("all_epics/EPIC-ORDER-9999.md", "# Lower index\n## Fields\ninvalid\n")
        higher = self.write("all_epics/EPIC-ORDER-10000.md", "# Higher index\n## Fields\ninvalid\n")
        result = place()
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(lower), result.stderr)
        self.assertNotIn(str(higher), result.stderr)
        lower.write_text("# Lower index\n## Fields\n\n| Name | Value |\n| --- | --- |\n| FIELD_ID | EPIC-ORDER-9999 |\n", encoding="utf-8")
        higher.write_text("# Higher index\n", encoding="utf-8")
        result = place()
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(placeholder), result.stderr)
        for number in (1, 2):
            assigned = f"EPIC-ORDER-{number:04d}"
            self.assertIn(f"| FIELD_ID | {assigned} |", lower.with_name(f"{assigned}.md").read_text())

        placeholder.write_text("# Placeholder index\n", encoding="utf-8")
        result = place()
        self.assertIn("EPIC-A-0000.md -> EPIC-A-0001.md", result.stdout)
        self.assertIn("| FIELD_ID | EPIC-A-0001 |", placeholder.with_name("EPIC-A-0001.md").read_text(encoding="utf-8"))
