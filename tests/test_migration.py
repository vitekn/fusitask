import unittest

from fusitask.configuration import Configuration, RepositorySettings, WorkflowMigration
from fusitask.migration import merge_groups, plan_workflow_migration
from fusitask.model.field_definition import FieldDefinition


def configuration(values, version, *steps, default=None):
    """Return a configuration with the task workflow `values`, `configVersion` `version`, and migration `steps`."""
    workflow = FieldDefinition("enum", True, default, tuple(values))
    return Configuration(RepositorySettings(1, "master", workflow, version, steps), {}, ())


V1 = configuration(["TODO", "IN_PROGRESS", "DONE"], 1)


class PlanWorkflowMigrationTests(unittest.TestCase):
    def test_renames_and_moves_dropped_statuses_to_the_dash_target_or_the_default(self):
        step = WorkflowMigration(1, 2, {"TODO": "BACKLOG", "-": "DONE"})
        working = configuration(["BACKLOG", "DONE", "REVIEW"], 2, step, default="BACKLOG")
        self.assertEqual(plan_workflow_migration(V1, working),
                         {"TODO": "BACKLOG", "IN_PROGRESS": "DONE", "DONE": "DONE"})
        without_dash = configuration(["BACKLOG", "DONE"], 2, WorkflowMigration(1, 2, {"TODO": "BACKLOG"}),
                                     default="BACKLOG")
        self.assertEqual(plan_workflow_migration(V1, without_dash)["IN_PROGRESS"], "BACKLOG")

    def test_composes_steps_from_the_committed_version(self):
        working = configuration(
            ["READY", "DONE"], 3,
            WorkflowMigration(1, 2, {"TODO": "BACKLOG", "-": "BACKLOG"}),
            WorkflowMigration(2, 3, {"BACKLOG": "READY"}),
        )
        self.assertEqual(plan_workflow_migration(V1, working),
                         {"TODO": "READY", "IN_PROGRESS": "READY", "DONE": "DONE"})
        committed = configuration(["BACKLOG", "DONE"], 2)
        self.assertEqual(plan_workflow_migration(committed, working), {"BACKLOG": "READY", "DONE": "DONE"})

    def test_an_unchanged_version_keeps_each_status_or_plans_nothing(self):
        self.assertIsNone(plan_workflow_migration(V1, configuration(["TODO", "IN_PROGRESS", "DONE"], 1)))
        self.assertEqual(plan_workflow_migration(V1, configuration(["TODO", "IN_PROGRESS", "REVIEW", "DONE"], 1)),
                         {"TODO": "TODO", "IN_PROGRESS": "IN_PROGRESS", "DONE": "DONE"})

    def test_rejects_a_lower_version_a_missing_step_and_unknown_statuses(self):
        for committed, working, message in (
            (V1, configuration(["TODO", "DONE"], 1), "drops IN_PROGRESS: raise configVersion"),
            (configuration(["TODO"], 2), V1, "below the committed configVersion 2"),
            (V1, configuration(["TODO"], 2), "a step from the committed configVersion 1"),
            (V1, configuration(["TODO"], 2, WorkflowMigration(1, 2, {"WAITING": "TODO"})), "rename WAITING"),
            (V1, configuration(["TODO"], 2, WorkflowMigration(1, 2, {"DONE": "SHIPPED"})), "target SHIPPED"),
            (V1, configuration(["TODO"], 2, WorkflowMigration(1, 2, {"-": "SHIPPED"})), "target SHIPPED"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                plan_workflow_migration(committed, working)


class MergeGroupsTests(unittest.TestCase):
    def test_a_rename_keeps_its_place_and_a_merge_appends_after_the_kept_group(self):
        groups = {"TODO": [1], "IN_PROGRESS": [2], "DONE": [3], "BACKLOG": []}
        mapping = {"TODO": "BACKLOG", "IN_PROGRESS": "DONE", "DONE": "DONE"}
        self.assertEqual(merge_groups(groups, mapping, {"DONE"}), {"BACKLOG": [1], "DONE": [3, 2]})
