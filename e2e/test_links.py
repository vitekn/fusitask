"""Link the seeded cards from one end at a time, as `docs/workflows.md` shows, and find the other end written."""

from datetime import datetime, timedelta
import re
import unittest

from harness import E2ETestCase


ADDRESS = "all_tasks/TASK-FOO-0001.md"
POSTCODE = "all_tasks/TASK-FOO-0002.md"
CHARGE = "all_tasks/TASK-FOO-0003.md"
CHECKOUT = "all_epics/EPIC-FOO-0001.md"
SPRINT = "all_sprints/SPRINT-FOO-0001.md"
ANA = "all_users/Ana_Silva.md"


class LinkTests(E2ETestCase):
    def setUp(self):
        """Set up the shipped tracker and publish the seeded cards."""
        super().setUp()
        self.expect_success(*self.tracker.set_up(), *self.tracker.seed())

    def test_epic_membership(self):
        self.tracker.edit("Add the task to the epic from the task", ADDRESS, "## Epics\n",
                          "## Epics\n- EPIC-FOO-0001\n")
        publish = self.expect_published("Publish the task")
        self.expect_card(publish, ADDRESS, "## Epics\n- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)\n")
        self.expect_card(publish, CHECKOUT,
                         "## Tasks\n- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Validate the shipping address\n")

        self.tracker.edit("Add another task from the epic", CHECKOUT, "## Tasks\n", "## Tasks\n- TASK-FOO-0002\n")
        publish = self.expect_published("Publish the epic")
        self.expect_card(publish, CHECKOUT, "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Check the postcode\n")
        self.expect_card(publish, POSTCODE, "## Epics\n- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_task_dependencies(self):
        self.tracker.edit("Block a task that does not exist", ADDRESS, "## Depends on\n",
                          "## Depends on\n- blocks TASK-FOO-0009\n")
        self.expect_refused("Publish the link", ADDRESS, 14, "an existing card all_tasks/TASK-FOO-0009.md")
        self.tracker.edit("Name an existing task, as the message says", ADDRESS, "TASK-FOO-0009", "TASK-FOO-0002")
        publish = self.expect_published("Publish the fixed link")
        self.expect_card(publish, ADDRESS, "- blocks [TASK-FOO-0002](TASK-FOO-0002.md) Check the postcode\n")
        self.expect_card(publish, POSTCODE,
                         "- is blocked by [TASK-FOO-0001](TASK-FOO-0001.md) Validate the shipping address\n")

        self.tracker.edit("Mark a duplicate", ADDRESS, "## Depends on\n", "## Depends on\n- duplicates TASK-FOO-0003\n")
        publish = self.expect_published("Publish the duplicate")
        self.expect_card(publish, ADDRESS, "- duplicates [TASK-FOO-0003](TASK-FOO-0003.md) Charge the card\n")
        self.expect_card(publish, CHARGE,
                         "- is duplicated by [TASK-FOO-0001](TASK-FOO-0001.md) Validate the shipping address\n")

        self.tracker.edit("Relate a task to itself", POSTCODE, "## Depends on\n",
                          "## Depends on\n- relates to TASK-FOO-0002\n")
        self.expect_refused("Publish the self-link", POSTCODE, 14, "a link to a different task")
        self.tracker.edit("Name a different task, as the message says", POSTCODE, "- relates to TASK-FOO-0002",
                          "- relates to TASK-FOO-0003")
        publish = self.expect_published("Publish the related task")
        self.expect_card(publish, POSTCODE, "- relates to [TASK-FOO-0003](TASK-FOO-0003.md) Charge the card\n")
        self.expect_card(publish, CHARGE, "- relates to [TASK-FOO-0002](TASK-FOO-0002.md) Check the postcode\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_unknown_role(self):
        self.tracker.edit("Link a task with an unknown role", ADDRESS, "## Depends on\n",
                          "## Depends on\n- depends on TASK-FOO-0002\n")
        self.expect_refused("Publish the link", ADDRESS, 14,
                            "one task relationship before the task ID: is blocked by, blocks, duplicates, "
                            "is duplicated by, clones, is cloned by, relates to")
        self.tracker.edit("Write a role the message names", ADDRESS, "- depends on", "- is blocked by")
        publish = self.expect_published("Publish the fixed link")
        self.expect_card(publish, POSTCODE,
                         "- blocks [TASK-FOO-0001](TASK-FOO-0001.md) Validate the shipping address\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_assignees(self):
        for path, section, row in (
            (ADDRESS, "Tasks", "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Validate the shipping address\n"),
            (CHECKOUT, "Epics", "- [EPIC-FOO-0001](../all_epics/EPIC-FOO-0001.md)\n"),
        ):
            self.tracker.edit(f"Assign {path} to Ana", path, "| FIELD_ASSIGNEE | |", "| FIELD_ASSIGNEE | Ana_Silva |")
            publish = self.expect_published(f"Publish {path}")
            self.expect_card(publish, ANA, f"## {section}\n{row}")
        self.expect_success(self.tracker.check("Check every card"))

    def test_sprint_lifecycle(self):
        self.tracker.edit("Assign a task to Ana", ADDRESS, "| FIELD_ASSIGNEE | |", "| FIELD_ASSIGNEE | Ana_Silva |")
        self.tracker.edit("Plan the TODO tasks", SPRINT, "### TODO\n",
                          "### TODO\n- TASK-FOO-0001\n- TASK-FOO-0002\n")
        self.tracker.edit("Plan the task in progress", SPRINT, "### IN_PROGRESS\n",
                          "### IN_PROGRESS\n- TASK-FOO-0003\n")
        address = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Validate the shipping address Assignee:[Ana_Silva]\n"
        postcode = "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Check the postcode Assignee:[]\n"
        charge = "- [TASK-FOO-0003](../all_tasks/TASK-FOO-0003.md) Charge the card Assignee:[]\n"
        publish = self.expect_published("Publish the plan")
        self.expect_card(publish, SPRINT, f"### TODO\n{address}{postcode}### IN_PROGRESS\n{charge}### DONE\n")
        self.expect_backlinks(publish, "Backlog", "OPEN")

        self.move_sprint("Start the sprint", "backlog", "active", "OPEN")
        publish = self.expect_published("Publish the started sprint")
        self.expect_card(publish, "projects/FOO/sprints/active.md", "Backlog [RUNNING]\n")
        self.expect_backlinks(publish, "Active", "RUNNING")
        running = self.schedule()
        self.expect(publish, running["STATE"] == "RUNNING" and running["DURATION"] == "P14D"
                    and self.time(running["END_TIME"]) - self.time(running["START_TIME"]) == timedelta(days=14),
                    "starting the sprint schedules it for 14 days")

        self.tracker.edit("Start work on the task", ADDRESS, "| FIELD_STATUS | TODO |",
                          "| FIELD_STATUS | IN_PROGRESS |")
        publish = self.expect_published("Publish the status")
        self.expect_card(publish, SPRINT, f"### TODO\n{postcode}### IN_PROGRESS\n{charge}{address}### DONE\n")

        self.move_sprint("Close the sprint", "active", "completed", "RUNNING")
        publish = self.expect_published("Publish the closed sprint")
        self.expect_card(publish, "projects/FOO/sprints/completed.md", "Backlog [CLOSED]\n")
        self.expect_backlinks(publish, "Completed", "CLOSED")
        self.expect_card(publish, SPRINT, f"### TODO\n{postcode}### IN_PROGRESS\n{charge}{address}### DONE\n")
        closed = self.schedule()
        self.expect(publish, closed["STATE"] == "CLOSED" and closed["START_TIME"] == running["START_TIME"]
                    and closed["END_TIME"] == closed["CLOSED_AT"] != "" and closed["DURATION"] != "P14D",
                    "closing the sprint keeps its start, ends it at the closure time, and recomputes its duration")
        self.expect_success(self.tracker.check("Check every card"))

    def move_sprint(self, purpose, source, target, state):
        """Move the row of `SPRINT-FOO-0001`, at `state`, from the project's sprint list `source` to the empty list
        `target`, for `purpose`."""
        row = f"- [SPRINT-FOO-0001](../../../all_sprints/SPRINT-FOO-0001.md) Backlog [{state}]\n"
        self.tracker.edit(f"{purpose}: take its row from {source}.md", f"projects/FOO/sprints/{source}.md", row, "")
        heading = f"# {target.capitalize()}\n"
        self.tracker.edit(f"{purpose}: put the row in {target}.md", f"projects/FOO/sprints/{target}.md", heading,
                          heading + row)

    def expect_backlinks(self, step, group, state):
        """Expect each task to link `SPRINT-FOO-0001`, at `state`, under `### <group>` after `step`."""
        for path in (ADDRESS, POSTCODE, CHARGE):
            self.expect_card(step, path, f"### {group}\n- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Backlog "
                                         f"[{state}]\n")

    def schedule(self):
        """Return the values of the sprint's fields by name without `FIELD_`."""
        card = (self.tracker.repo / "tracking" / SPRINT).read_text(encoding="utf-8")
        return dict(re.findall(r"^\| FIELD_(\w+) \| (?:(.*) )?\|$", card, re.MULTILINE))

    def time(self, value):
        """Return the UTC time `value` of a card as a datetime."""
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


if __name__ == "__main__":
    unittest.main()
