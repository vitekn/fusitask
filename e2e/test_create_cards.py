"""Create each kind of card as `tracking/README.md` shows, publish a typical copying mistake, and fix it from the
message."""

import unittest

from harness import E2ETestCase


class CreateCardTests(E2ETestCase):
    def setUp(self):
        """Set up the shipped tracker."""
        super().setUp()
        self.expect_success(*self.tracker.set_up())

    def test_projects(self):
        for code in ("FOO", "BAR"):
            self.expect_success(self.tracker.run(f"Create project {code}", "python3", "git-store/create-project.py",
                                                 code))
            publish = self.expect_published(f"Publish project {code}")
            self.expect(publish, f"A\ttracking/projects/{code}/readme.md" in publish.changed
                        and f"A\ttracking/all_sprints/SPRINT-{code}-0001.md" in publish.changed,
                        "the commit holds the project and its backlog sprint")
            self.expect_card(publish, f"projects/{code}/sprints/backlog.md",
                             f"- [SPRINT-{code}-0001](../../../all_sprints/SPRINT-{code}-0001.md) Backlog [OPEN]")
        self.expect_success(self.tracker.check("Check every card"))

    def test_profiles(self):
        self.tracker.copy_template("Write Ana's profile with a lowercase name", "user", "all_users/ana_silva.md",
                                   FULL_NAME="Ana Silva", USER_ID="ana_silva")
        self.tracker.copy_template("Write Ben's profile", "user", "all_users/Ben_Lee.md", FULL_NAME="Ben Lee",
                                   USER_ID="Ben_Lee")
        publish = self.expect_published("Publish the profiles")
        self.expect(publish, "fusitask: placed ana_silva.md as Ana_Silva.md" in publish.stderr,
                    "the hook capitalizes the profile's name")
        self.expect_card(publish, "all_users/Ana_Silva.md", "| FIELD_ID | Ana_Silva |")
        self.expect(publish, "A\ttracking/all_users/Ben_Lee.md" in publish.changed, "Ben's profile keeps its name")
        self.expect_success(self.tracker.check("Check every card"))

    def test_epics(self):
        self.create_project()
        self.tracker.copy_template("Write Ben's profile", "user", "all_users/Ben_Lee.md", FULL_NAME="Ben Lee",
                                   USER_ID="Ben_Lee")
        self.expect_published("Publish the profile")

        self.tracker.copy_template("Write the first epic with the second epic's ID", "epic",
                                   "all_epics/EPIC-FOO-0001.md", TITLE="Checkout", EPIC_ID="EPIC-FOO-0002")
        publish = self.expect_published("Publish the epic draft")
        self.expect_card(publish, "all_epics/EPIC-FOO-0001.md", "| FIELD_ID | EPIC-FOO-0001 |")
        self.expect_card(publish, "projects/FOO/readme.md",
                         "## Epics\n- [EPIC-FOO-0001](../../all_epics/EPIC-FOO-0001.md) Checkout\n")
        self.tracker.edit("Change the committed epic's ID", "all_epics/EPIC-FOO-0001.md",
                          "| FIELD_ID | EPIC-FOO-0001 |", "| FIELD_ID | EPIC-FOO-0002 |")
        self.expect_refused("Publish the changed ID", "all_epics/EPIC-FOO-0001.md", 7,
                            "Set this row back to | FIELD_ID | EPIC-FOO-0001 |")
        self.tracker.edit("Set the row back, as the message says", "all_epics/EPIC-FOO-0001.md",
                          "| FIELD_ID | EPIC-FOO-0002 |", "| FIELD_ID | EPIC-FOO-0001 |")
        diff = self.tracker.git("Compare the files with the last commit", "diff", "--name-only", "HEAD")
        self.expect(diff, diff.stdout == "", "the restored card leaves nothing to publish")

        self.tracker.copy_template("Write the second epic", "epic", "all_epics/EPIC-FOO-0002.md", TITLE="Payments",
                                   EPIC_ID="EPIC-FOO-0002")
        self.tracker.edit("Assign the epic to someone without a profile", "all_epics/EPIC-FOO-0002.md",
                          "| FIELD_ASSIGNEE | |", "| FIELD_ASSIGNEE | Carl_Diaz |")
        self.expect_refused("Publish the epic", "all_epics/EPIC-FOO-0002.md", 8,
                            "an existing user profile all_users/Carl_Diaz.md")
        self.tracker.edit("Assign the epic to an existing profile, as the message says", "all_epics/EPIC-FOO-0002.md",
                          "| FIELD_ASSIGNEE | Carl_Diaz |", "| FIELD_ASSIGNEE | Ben_Lee |")
        publish = self.expect_published("Publish the assigned epic")
        self.expect_card(publish, "all_users/Ben_Lee.md", "## Epics\n- [EPIC-FOO-0002](../all_epics/EPIC-FOO-0002.md)\n")
        self.expect_card(publish, "projects/FOO/readme.md",
                         "- [EPIC-FOO-0001](../../all_epics/EPIC-FOO-0001.md) Checkout\n"
                         "- [EPIC-FOO-0002](../../all_epics/EPIC-FOO-0002.md) Payments\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_tasks(self):
        self.create_project()
        self.tracker.copy_template("Write a task without replacing its ID", "task", "all_tasks/TASK-FOO-0001.md",
                                   TITLE="Validate the shipping address")
        self.expect_refused("Publish the task", "all_tasks/TASK-FOO-0001.md", 7,
                            "Set this row to | FIELD_ID | TASK-<PROJECT>-0000 |, replacing <PROJECT> with the project "
                            "code")
        self.tracker.edit("Write the ID the message gives", "all_tasks/TASK-FOO-0001.md", "| FIELD_ID | {{TASK_ID}} |",
                          "| FIELD_ID | TASK-FOO-0000 |")
        publish = self.expect_published("Publish the fixed task")
        self.expect_card(publish, "all_tasks/TASK-FOO-0001.md", "| FIELD_ID | TASK-FOO-0001 |")
        self.expect_card(publish, "projects/FOO/readme.md",
                         "## Tasks\n- [TASK-FOO-0001](../../all_tasks/TASK-FOO-0001.md)")

        self.tracker.copy_template("Write a task draft", "task", "all_tasks/postcode.md", TITLE="Check the postcode",
                                   TASK_ID="TASK-FOO-0000")
        publish = self.expect_published("Publish the draft")
        self.expect(publish, "fusitask: placed postcode.md as TASK-FOO-0002.md" in publish.stderr,
                    "the hook gives the draft the next number")
        self.expect_card(publish, "all_tasks/TASK-FOO-0002.md", "| FIELD_ID | TASK-FOO-0002 |")

        self.tracker.copy_template("Write a task", "task", "all_tasks/TASK-FOO-0003.md", TITLE="Charge the card",
                                   TASK_ID="TASK-FOO-0003")
        self.tracker.edit("Set a status outside the workflow", "all_tasks/TASK-FOO-0003.md", "| FIELD_STATUS | TODO |",
                          "| FIELD_STATUS | BLOCKED |")
        self.expect_refused("Publish the task", "all_tasks/TASK-FOO-0003.md", 9,
                            "'BLOCKED' is not one of the declared values: TODO, IN_PROGRESS, DONE")
        self.tracker.edit("Set a status the message names", "all_tasks/TASK-FOO-0003.md", "| FIELD_STATUS | BLOCKED |",
                          "| FIELD_STATUS | IN_PROGRESS |")
        self.expect_published("Publish the fixed task")
        self.expect_success(self.tracker.check("Check every card"))

    def test_sprints(self):
        self.create_project()
        self.tracker.copy_template("Write a sprint", "sprint", "all_sprints/SPRINT-FOO-0002.md", TITLE="Checkout pilot",
                                   SPRINT_ID="SPRINT-FOO-0002")
        self.tracker.edit("Give the sprint a duration but no start", "all_sprints/SPRINT-FOO-0002.md",
                          "| FIELD_DURATION | |", "| FIELD_DURATION | P14D |")
        self.expect_refused("Publish the sprint", "all_sprints/SPRINT-FOO-0002.md", 4,
                            "at least two of FIELD_START_TIME, FIELD_END_TIME and FIELD_DURATION")
        self.tracker.edit("Add the start, as the message says", "all_sprints/SPRINT-FOO-0002.md",
                          "| FIELD_START_TIME | |", "| FIELD_START_TIME | 2027-01-04T09:00:00Z |")
        publish = self.expect_published("Publish the fixed sprint")
        self.expect_card(publish, "all_sprints/SPRINT-FOO-0002.md", "| FIELD_END_TIME | 2027-01-18T09:00:00Z |")
        self.expect_card(publish, "projects/FOO/sprints/backlog.md",
                         "- [SPRINT-FOO-0002](../../../all_sprints/SPRINT-FOO-0002.md) Checkout pilot [OPEN]")
        self.expect_success(self.tracker.check("Check every card"))

    def test_seed_publishes_every_card(self):
        self.expect_success(*self.tracker.seed())
        check = self.tracker.check("Check every card")
        self.expect_success(check)
        self.expect(check, check.stdout.startswith("18 cards, 0 diagnostics"), "the tracker holds the 18 seeded cards")
        self.expect_pushed(self.tracker, check)

    def create_project(self):
        """Create and publish project `FOO`."""
        self.expect_success(self.tracker.run("Create project FOO", "python3", "git-store/create-project.py", "FOO"))
        self.expect_published("Publish project FOO")


if __name__ == "__main__":
    unittest.main()
