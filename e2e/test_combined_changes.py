"""Change several cards in one publish, recover from an error midway, and take in changes from another clone."""

from pathlib import Path
import re
import unittest

from harness import E2ETestCase


ADDRESS = "all_tasks/TASK-FOO-0001.md"
POSTCODE = "all_tasks/TASK-FOO-0002.md"
CHARGE = "all_tasks/TASK-FOO-0003.md"
CHECKOUT = "all_epics/EPIC-FOO-0001.md"
PAYMENTS = "all_epics/EPIC-FOO-0002.md"
SPRINT = "all_sprints/SPRINT-FOO-0001.md"
PILOT = "all_sprints/SPRINT-FOO-0002.md"
ANA = "all_users/Ana_Silva.md"
BEN = "all_users/Ben_Lee.md"
PROJECT = "projects/FOO/readme.md"


class CombinedChangeTests(E2ETestCase):
    def setUp(self):
        """Publish the seeded cards, with the address task in the Checkout epic and a running sprint, blocking the
        postcode task, and assigned to Ana."""
        super().setUp()
        self.expect_success(*self.tracker.set_up(), *self.tracker.seed())
        self.tracker.edit("Add the task to an epic", ADDRESS, "## Epics\n", "## Epics\n- EPIC-FOO-0001\n")
        self.tracker.edit("Block another task", ADDRESS, "## Depends on\n", "## Depends on\n- blocks TASK-FOO-0002\n")
        self.tracker.edit("Assign the task", ADDRESS, "| FIELD_ASSIGNEE | |", "| FIELD_ASSIGNEE | Ana_Silva |")
        self.tracker.edit("Plan the task", SPRINT, "### TODO\n", "### TODO\n- TASK-FOO-0001\n")
        row = "- [SPRINT-FOO-0001](../../../all_sprints/SPRINT-FOO-0001.md) Backlog [OPEN]\n"
        self.tracker.edit("Take the sprint from the backlog", "projects/FOO/sprints/backlog.md", row, "")
        self.tracker.edit("Start the sprint", "projects/FOO/sprints/active.md", "# Active\n", f"# Active\n{row}")
        self.expect_published("Publish the links")

    def test_edits_of_several_cards_in_one_publish(self):
        self.tracker.edit("Rename the task", ADDRESS, "# Validate the shipping address\n", "# Validate the address\n")
        self.tracker.edit("Start the task", ADDRESS, "| FIELD_STATUS | TODO |", "| FIELD_STATUS | IN_PROGRESS |")
        self.tracker.edit("Reassign the task", ADDRESS, "| FIELD_ASSIGNEE | Ana_Silva |",
                          "| FIELD_ASSIGNEE | Ben_Lee |")
        payments = "- [EPIC-FOO-0002](../../all_epics/EPIC-FOO-0002.md) Payments\n"
        self.tracker.edit("Nest an epic in the project", PROJECT, payments, f"  {payments}")
        self.tracker.edit("Comment on the other task", POSTCODE, "<!-- ### COMMENT -->\n",
                          "<!-- ### COMMENT -->\n### COMMENT\nReady once the address is valid.\n")
        publish = self.expect_published("Publish all the edits")

        written = re.findall(r"^fusitask: (?:applied|updated) (\S+)$", publish.stderr, re.MULTILINE)
        self.expect(publish, sorted(written) == ["ANA_SILVA", "BEN_LEE", "EPIC-FOO-0001", "EPIC-FOO-0002",
                                                 "PROJECT-FOO", "SPRINT-FOO-0001", "TASK-FOO-0001", "TASK-FOO-0002"],
                    "the hook writes each affected card once")
        self.expect(publish, publish.changed.splitlines() == [
            f"M\ttracking/{path}" for path in (CHECKOUT, PAYMENTS, SPRINT, ADDRESS, POSTCODE, ANA, BEN, PROJECT)],
                    "the commit holds exactly the affected cards")
        row = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Validate the address"
        self.expect_card(publish, CHECKOUT, f"## Linked epics\n- [EPIC-FOO-0002](EPIC-FOO-0002.md)\n## Tasks\n{row}\n")
        self.expect_card(publish, PAYMENTS, "- has parent [EPIC-FOO-0001](EPIC-FOO-0001.md) Checkout\n")
        self.expect_card(publish, SPRINT, f"### TODO\n### IN_PROGRESS\n{row} Assignee:[Ben_Lee]\n### DONE\n")
        self.expect_unlisted(publish, ANA, "TASK-FOO-0001")
        self.expect_card(publish, BEN, f"## Tasks\n{row}\n")
        self.expect_card(publish, POSTCODE,
                         "## Depends on\n- is blocked by [TASK-FOO-0001](TASK-FOO-0001.md) Validate the address\n")
        self.expect_card(publish, POSTCODE, "\n\nReady once the address is valid.\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_error_midway(self):
        self.tracker.edit("Rename the first task", ADDRESS, "# Validate the shipping address\n",
                          "# Validate the address\n")
        self.tracker.edit("Link the second task to a missing epic", POSTCODE, "## Epics\n",
                          "## Epics\n- EPIC-FOO-0009\n")
        self.tracker.edit("Assign the third task", CHARGE, "| FIELD_ASSIGNEE | |", "| FIELD_ASSIGNEE | Ben_Lee |")
        publish = self.expect_refused("Publish the edits", POSTCODE, 13, "an existing card all_epics/EPIC-FOO-0009.md")
        renamed = "- [TASK-FOO-0001](../all_tasks/TASK-FOO-0001.md) Validate the address\n"
        self.expect_card(publish, CHECKOUT, renamed)
        self.expect_unlisted(publish, BEN, "TASK-FOO-0003")
        # The hook had completed the row before it found the error, so the message shows the full link.
        self.tracker.edit("Fix the row the message shows", POSTCODE,
                          "- [EPIC-FOO-0009](../all_epics/EPIC-FOO-0009.md)\n", "- EPIC-FOO-0002\n")
        publish = self.expect_published("Publish again")
        self.expect_card(publish, CHECKOUT, renamed)
        self.expect_card(publish, PAYMENTS, "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Check the postcode\n")
        self.expect_card(publish, BEN, "## Tasks\n- [TASK-FOO-0003](../all_tasks/TASK-FOO-0003.md) Charge the card\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_disagreeing_ends_of_a_link(self):
        self.tracker.edit("Change the role at one end", ADDRESS, "- blocks ", "- duplicates ")
        self.tracker.edit("Change the role differently at the other end", POSTCODE, "- is blocked by ", "- relates to ")
        self.expect_refused("Publish both ends", POSTCODE, 14,
                            "a change on only one side of the task link to TASK-FOO-0001")
        self.tracker.edit("Undo one side, as the message says", POSTCODE, "- relates to ", "- is blocked by ")
        publish = self.expect_published("Publish the other side")
        self.expect_card(publish, ADDRESS, "- duplicates [TASK-FOO-0002](TASK-FOO-0002.md) Check the postcode\n")
        self.expect_card(publish, POSTCODE,
                         "- is duplicated by [TASK-FOO-0001](TASK-FOO-0001.md) Validate the shipping address\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_publish_takes_in_what_another_clone_published(self):
        clone = self.clone()
        self.publish_from(clone, POSTCODE, "# Check the postcode\n", "# Look up the postcode\n")
        clone.copy_template("Write a task draft in the clone", "task", "all_tasks/theirs.md", TITLE="Print a receipt",
                            TASK_ID="TASK-FOO-0000")
        publish = clone.publish("Publish the draft from the clone")
        self.expect_success(publish)
        self.expect_pushed(clone, publish)

        self.tracker.edit("Rename an epic", PAYMENTS, "# Payments\n", "# Payment methods\n")
        self.tracker.copy_template("Write another task draft", "task", "all_tasks/ours.md", TITLE="Refund an order",
                                   TASK_ID="TASK-FOO-0000")
        publish = self.expect_published("Publish without pulling first")
        self.expect_card(publish, PROJECT, "- [EPIC-FOO-0002](../../all_epics/EPIC-FOO-0002.md) Payment methods\n")
        self.expect_card(publish, ADDRESS, "- blocks [TASK-FOO-0002](TASK-FOO-0002.md) Look up the postcode\n")
        self.expect_card(publish, "all_tasks/TASK-FOO-0004.md", "# Print a receipt\n")
        self.expect_card(publish, "all_tasks/TASK-FOO-0005.md", "# Refund an order\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_edits_that_conflict_with_what_another_clone_published(self):
        self.publish_from(self.clone(), POSTCODE, "# Check the postcode\n", "# Look up the postcode\n")
        self.tracker.edit("Rename the same task", POSTCODE, "# Check the postcode\n", "# Verify the postcode\n")
        advice = f"tracking/{POSTCODE}\nfusitask: then run git publish again\n"
        self.expect_stopped("Publish the other title", advice)
        self.expect_stopped("Publish without choosing a title", advice)
        self.resolve(POSTCODE, "# Verify the postcode\n")
        publish = self.expect_published("Publish the chosen title")
        self.expect_no_stash(publish)
        self.expect_card(publish, ADDRESS, "- blocks [TASK-FOO-0002](TASK-FOO-0002.md) Verify the postcode\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_uncommitted_card_whose_number_another_clone_published(self):
        clone = self.clone()
        for tracker, title in ((clone, "Print a receipt"), (self.tracker, "Refund an order")):
            self.write_card(tracker, "TASK-FOO-0004", title)
        self.expect_success(clone.publish("Publish from the clone"))
        self.tracker.edit("Rename an epic", PAYMENTS, "# Payments\n", "# Payment methods\n")
        publish = self.expect_published("Publish the same number")
        self.expect_renumbered(publish, "TASK-FOO-0004", "TASK-FOO-0005")
        self.expect_card(publish, "all_tasks/TASK-FOO-0004.md", "# Print a receipt\n")
        self.expect_card(publish, "all_tasks/TASK-FOO-0005.md", "# Refund an order\n")
        self.expect_card(publish, PAYMENTS, "# Payment methods\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_committed_task_whose_number_another_clone_published(self):
        clone = self.clone()
        self.write_card(clone, "TASK-FOO-0004", "Print a receipt")
        self.expect_success(clone.publish("Publish from the clone"))
        published = (clone.repo / "tracking/all_tasks/TASK-FOO-0004.md").read_text(encoding="utf-8")

        self.write_card(self.tracker, "TASK-FOO-0004", "Refund an order")
        self.commit_all("Add the refund")
        self.tracker.edit("Block it with another task", CHARGE, "## Depends on\n",
                          "## Depends on\n- blocks TASK-FOO-0004\n")
        self.tracker.edit("Mention it", POSTCODE, "## Description\n",
                          "## Description\n\nSee _TASK-FOO-0004_ and task-foo-0004, not TASK-FOO-00041.\n")
        self.commit("all_tasks/TASK-FOO-0004.md", "## Epics\n", "## Epics\n- EPIC-FOO-0001\n", "Link the refund")
        self.commit("all_tasks/TASK-FOO-0004.md", "# Refund an order\n", "# Refund the order\n", "Rename the refund")
        details = self.tracker.git("Show the commits", "log", "-3", "--format=%an %ae %aI %B").stdout
        self.tracker.edit("Assign it without committing", "all_tasks/TASK-FOO-0004.md", "| FIELD_ASSIGNEE | |",
                          "| FIELD_ASSIGNEE | Ben_Lee |")

        publish = self.expect_published("Publish the commits and the edit")
        self.expect_renumbered(publish, "TASK-FOO-0004", "TASK-FOO-0005")
        self.expect(publish, self.tracker.git("Show the commits", "log", "-3", "--format=%an %ae %aI %B",
                                              "HEAD~1").stdout == details,
                    "the commits keep their author, date, and message")
        self.expect_card(publish, "all_tasks/TASK-FOO-0004.md", published)
        self.expect_card(publish, "all_tasks/TASK-FOO-0005.md", "# Refund the order\n")
        self.expect_card(publish, "all_tasks/TASK-FOO-0005.md", "| FIELD_ID | TASK-FOO-0005 |\n"
                         "| FIELD_ASSIGNEE | Ben_Lee |\n")
        self.expect_card(publish, CHARGE, "- blocks [TASK-FOO-0005](TASK-FOO-0005.md) Refund the order\n")
        self.expect_card(publish, CHECKOUT, "- [TASK-FOO-0005](../all_tasks/TASK-FOO-0005.md) Refund the order\n")
        self.expect_card(publish, BEN, "- [TASK-FOO-0005](../all_tasks/TASK-FOO-0005.md) Refund the order\n")
        self.expect_card(publish, POSTCODE, "See _TASK-FOO-0005_ and TASK-FOO-0005, not TASK-FOO-00041.\n")
        self.expect_listed_once(publish, PROJECT, "TASK-FOO-0004", "TASK-FOO-0005")
        self.expect_success(self.tracker.check("Check every card"))

    def test_several_tasks_after_one_published(self):
        clone = self.clone()
        self.write_card(clone, "TASK-FOO-0004", "Print a receipt")
        self.expect_success(clone.publish("Publish from the clone"))
        for number, title in ((4, "Refund an order"), (5, "Cancel an order")):
            self.write_card(self.tracker, f"TASK-FOO-000{number}", title)
            self.commit_all(title)
        # The first commit's card takes the number that the second one had.
        self.commit("all_tasks/TASK-FOO-0004.md", "## Depends on\n", "## Depends on\n- blocks TASK-FOO-0005\n",
                    "Link")
        publish = self.expect_published("Publish both tasks")
        self.expect_renumbered(publish, "TASK-FOO-0004", "TASK-FOO-0005")
        self.expect_renumbered(publish, "TASK-FOO-0005", "TASK-FOO-0006")
        self.expect_card(publish, "all_tasks/TASK-FOO-0004.md", "# Print a receipt\n")
        self.expect_card(publish, "all_tasks/TASK-FOO-0005.md",
                         "- blocks [TASK-FOO-0006](TASK-FOO-0006.md) Cancel an order\n")
        self.expect_card(publish, "all_tasks/TASK-FOO-0006.md", "# Cancel an order\n")
        self.expect_listed_once(publish, PROJECT, "TASK-FOO-0004", "TASK-FOO-0005", "TASK-FOO-0006")
        self.expect_success(self.tracker.check("Check every card"))

    def test_task_after_an_archived_number_and_a_merge(self):
        clone = self.clone()
        catalog = "archive/all_tasks/readme.md"
        text = (clone.repo / "tracking" / catalog).read_text(encoding="utf-8")
        clone.edit("Archive a task", catalog, text, f"{text.rstrip()}\n## TASK-FOO-0007\n")
        self.expect_success(clone.publish("Publish the archive"))
        self.write_card(self.tracker, "TASK-FOO-0004", "Refund an order")
        self.commit_all("Add the refund")
        self.expect_success(self.tracker.git("Merge what is published", "pull", "-q", "--no-rebase", "--no-edit"))
        self.publish_from(clone, PAYMENTS, "# Payments\n", "# Payment methods\n")
        publish = self.expect_published("Publish the task")
        self.expect_renumbered(publish, "TASK-FOO-0004", "TASK-FOO-0008")
        self.expect_card(publish, "all_tasks/TASK-FOO-0008.md", "# Refund an order\n")
        self.expect_card(publish, PAYMENTS, "# Payment methods\n")
        self.expect_card(publish, catalog, "## TASK-FOO-0007\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_nested_epics_whose_number_another_clone_published(self):
        clone = self.clone()
        self.write_card(clone, "EPIC-FOO-0003", "Receipts")
        self.expect_success(clone.publish("Publish from the clone"))
        epic = "all_epics/EPIC-FOO-0003.md"
        self.write_card(self.tracker, "EPIC-FOO-0003", "Refunds")
        self.tracker.edit("Nest the epic", epic, "## Linked epics\n",
                          "## Linked epics\n- has parent EPIC-FOO-0001\n- EPIC-FOO-0002\n")
        self.commit_all("Add the epic between two others")
        publish = self.expect_published("Publish the epic")
        self.expect_renumbered(publish, "EPIC-FOO-0003", "EPIC-FOO-0004")
        self.expect_card(publish, epic, "# Receipts\n")
        self.expect_card(publish, "all_epics/EPIC-FOO-0004.md",
                         "- has parent [EPIC-FOO-0001](EPIC-FOO-0001.md) Checkout\n")
        tree = [line.split("]")[0] for line in (self.tracker.repo / "tracking" / PROJECT).read_text(
            encoding="utf-8").splitlines() if "- [EPIC-" in line]
        self.expect(publish, tree == ["- [EPIC-FOO-0001", "  - [EPIC-FOO-0004", "    - [EPIC-FOO-0002",
                                      "- [EPIC-FOO-0003"],
                    f"the project keeps the epic between its parent and child, not {tree}")
        self.expect_success(self.tracker.check("Check every card"))

    def test_sprint_whose_number_another_clone_published(self):
        clone = self.clone()
        self.write_card(clone, "SPRINT-FOO-0003", "Theirs")
        self.expect_success(clone.publish("Publish a sprint from the clone"))
        self.move_sprint(clone, "SPRINT-FOO-0003", "backlog", "active")
        self.expect_success(clone.publish("Start it"))
        sprint = "all_sprints/SPRINT-FOO-0003.md"
        self.write_card(self.tracker, "SPRINT-FOO-0003", "Ours")
        self.commit_all("Add our sprint")
        self.commit(sprint, "### TODO\n", "### TODO\n- TASK-FOO-0002\n", "Plan a task")
        self.move_sprint(self.tracker, "SPRINT-FOO-0003", "backlog", "active")
        self.commit_all("Start our sprint")
        self.move_sprint(self.tracker, "SPRINT-FOO-0003", "active", "completed")
        self.commit_all("Complete our sprint")
        closed = re.search(r"\| FIELD_CLOSED_AT \| \S+ \|\n", (self.tracker.repo / "tracking" / sprint).read_text(
            encoding="utf-8"))[0]

        publish = self.expect_published("Publish our sprint")
        self.expect_renumbered(publish, "SPRINT-FOO-0003", "SPRINT-FOO-0004")
        log = self.tracker.git("List the commits", "log", "-4", "--format=%s").stdout.splitlines()
        self.expect(publish, log == ["Complete our sprint", "Start our sprint", "Plan a task", "Add our sprint"],
                    "the publish keeps each commit")
        started = self.tracker.git("Show the lists after the start", "grep", "-l", "SPRINT-FOO-0004", "HEAD~1", "--",
                                   "tracking/projects").stdout
        self.expect(publish, started == "HEAD~1:tracking/projects/FOO/sprints/active.md\n",
                    "each commit lists the sprint by its state")
        self.expect_card(publish, "all_sprints/SPRINT-FOO-0004.md", closed)
        self.expect_card(publish, sprint, "# Theirs\n")
        self.expect_card(publish, POSTCODE, "### Completed\n- [SPRINT-FOO-0004](../all_sprints/SPRINT-FOO-0004.md)")
        lists = "projects/FOO/sprints"
        self.expect_listed_once(publish, f"{lists}/completed.md", "SPRINT-FOO-0004")
        self.expect_listed_once(publish, f"{lists}/active.md", "SPRINT-FOO-0003")
        self.expect_unlisted(publish, f"{lists}/active.md", "SPRINT-FOO-0004")
        self.expect_unlisted(publish, f"{lists}/backlog.md", "SPRINT-FOO-0004")
        self.expect_success(self.tracker.check("Check every card"))

    def test_draft_beside_unpublished_new_cards(self):
        self.publish_from(self.clone(), POSTCODE, "# Check the postcode\n", "# Look up the postcode\n")
        for number, title in ((4, "Refund an order"), (5, "Cancel an order")):
            self.write_card(self.tracker, f"TASK-FOO-000{number}", title)
            self.commit_all(title)
        self.tracker.copy_template("Write a draft", "task", "all_tasks/draft.md", TITLE="Print a receipt",
                                   TASK_ID="TASK-FOO-0000")
        publish = self.expect_published("Publish the commits and the draft")
        self.expect(publish, "renumbered" not in publish.stderr, "the commits keep their numbers")
        first = self.tracker.git("Show the first commit", "show", "--name-only", "--format=", "HEAD~2").stdout
        self.expect(publish, first.splitlines() == ["tracking/all_tasks/TASK-FOO-0004.md", f"tracking/{PROJECT}"],
                    "the first commit holds only its own card")
        self.expect_card(publish, "all_tasks/TASK-FOO-0005.md", "# Cancel an order\n")
        self.expect_card(publish, "all_tasks/TASK-FOO-0006.md", "# Print a receipt\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_unpublished_commit_and_edits_after_another_clone_published(self):
        clone = self.clone()
        self.publish_from(clone, POSTCODE, "# Check the postcode\n", "# Look up the postcode\n")
        published = clone.git("Show the published commit", "rev-parse", "HEAD").stdout
        # The first commit makes the published change again, so Git drops it.
        self.commit(POSTCODE, "# Check the postcode\n", "# Look up the postcode\n", "Same change")
        self.commit(PAYMENTS, "# Payments\n", "# Payment methods\n", "Rename the epic")
        details = self.tracker.git("Show the commit", "show", "-s", "--format=%an %ae %aI %B").stdout
        self.tracker.edit("Rename a task", CHARGE, "# Charge the card\n", "# Charge the customer\n")
        publish = self.expect_published("Publish the commits and the edit")
        self.expect(publish, self.tracker.git("Show the commit", "show", "-s", "--format=%an %ae %aI %B",
                                              "HEAD~1").stdout == details,
                    "the commit keeps its author, date, and message")
        self.expect(publish, self.tracker.git("Show its parent", "rev-parse", "HEAD~2").stdout == published,
                    "the published commit stays as it was")
        self.expect_card(publish, PROJECT, "- [EPIC-FOO-0002](../../all_epics/EPIC-FOO-0002.md) Payment methods\n")
        self.expect_card(publish, CHARGE, "# Charge the customer\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_conflict_resolution_that_drops_a_published_row(self):
        self.publish_from(self.clone(), CHARGE, "## Epics\n", "## Epics\n- EPIC-FOO-0001\n")
        self.commit(POSTCODE, "## Epics\n", "## Epics\n- EPIC-FOO-0001\n", "Add the postcode task")
        advice = f"tracking/{CHECKOUT}\nfusitask: then run git publish again, or git rebase --abort to go back\n"
        self.expect_stopped("Publish the other task of the epic", advice)
        self.expect_stopped("Publish without resolving the conflict", advice)
        ours = "- [TASK-FOO-0002](../all_tasks/TASK-FOO-0002.md) Check the postcode\n"
        self.resolve(CHECKOUT, ours)
        publish = self.expect_published("Publish the resolved commit")
        self.expect(publish, self.tracker.git("Show the commit", "log", "-1", "--format=%s").stdout
                    == "Add the postcode task\n", "the resolved commit keeps its message")
        self.expect_card(publish, CHECKOUT, ours)
        self.expect_unlisted(publish, CHECKOUT, "TASK-FOO-0003")
        self.expect_unlisted(publish, CHARGE, "EPIC-FOO-0001")
        self.expect_success(self.tracker.check("Check every card"))

    def test_commit_and_edits_that_both_conflict(self):
        clone = self.clone()
        clone.edit("Rename a task in the clone", CHARGE, "# Charge the card\n", "# Charge the buyer\n")
        self.publish_from(clone, POSTCODE, "# Check the postcode\n", "# Look up the postcode\n")
        self.commit(CHARGE, "# Charge the card\n", "# Charge the customer\n", "Rename the task")
        self.tracker.edit("Rename the other task", POSTCODE, "# Check the postcode\n", "# Verify the postcode\n")
        self.expect_stopped("Publish the commit and the edit", f"tracking/{CHARGE}\nfusitask: then run git publish")
        self.resolve(CHARGE, "# Charge the customer\n")
        self.expect_stopped("Publish the resolved commit", f"tracking/{POSTCODE}\nfusitask: then run git publish")
        self.resolve(POSTCODE, "# Verify the postcode\n")
        publish = self.expect_published("Publish the resolved edit")
        self.expect(publish, self.tracker.git("Show the first commit", "log", "-1", "--format=%s", "HEAD~1").stdout
                    == "Rename the task\n", "the commit keeps its message")
        self.expect_card(publish, ADDRESS, "- blocks [TASK-FOO-0002](TASK-FOO-0002.md) Verify the postcode\n")
        self.expect_card(publish, CHARGE, "# Charge the customer\n")
        self.expect_no_stash(publish)
        self.expect_success(self.tracker.check("Check every card"))

    def test_status_steps_of_a_task_whose_sprint_another_clone_started(self):
        self.tracker.edit("Allow only single steps", "CONFIG/repository.md", '    "default": "TODO"\n',
                          '    "default": "TODO",\n'
                          '    "transitions": {"TODO": ["IN_PROGRESS"], "IN_PROGRESS": ["DONE"]}\n')
        self.expect_published("Publish the workflow")
        self.tracker.edit("Plan a task", PILOT, "### TODO\n", "### TODO\n- TASK-FOO-0002\n")
        self.expect_published("Publish the plan")
        clone = self.clone()
        self.move_sprint(clone, "SPRINT-FOO-0002", "backlog", "active")
        self.expect_success(clone.publish("Start the sprint in the clone"))
        self.commit(POSTCODE, "| FIELD_STATUS | TODO |", "| FIELD_STATUS | IN_PROGRESS |", "Start the task")
        self.commit(POSTCODE, "| FIELD_STATUS | IN_PROGRESS |", "| FIELD_STATUS | DONE |", "Finish the task")
        publish = self.expect_published("Publish both steps")
        log = self.tracker.git("List the commits", "log", "-3", "--format=%s").stdout.splitlines()
        self.expect(publish, log[:2] == ["Finish the task", "Start the task"]
                    and log[2].startswith("update from Ben Lee"), "both commits follow the published one")
        self.expect_card(publish, PILOT, "### TODO\n### IN_PROGRESS\n### DONE\n- [TASK-FOO-0002]")
        self.expect_success(self.tracker.check("Check every card"))

    def test_commit_that_no_longer_fits_the_published_cards(self):
        clone = self.clone()
        self.move_sprint(clone, "SPRINT-FOO-0001", "active", "completed")
        self.expect_success(clone.publish("Complete the sprint in the clone"))
        self.tracker.edit("Rename a task", CHARGE, "# Charge the card\n", "# Charge the customer\n")
        self.commit(SPRINT, "### IN_PROGRESS\n", "### IN_PROGRESS\n- TASK-FOO-0003\n", "Plan another task")
        head = self.tracker.git("Show the commit", "rev-parse", "HEAD").stdout
        self.tracker.edit("Rename an epic", PAYMENTS, "# Payments\n", "# Payment methods\n")

        advice = "Fix the card and run git publish again"
        self.expect_stopped("Publish the plan", advice)
        abort = self.tracker.git("Go back, as the message says", "rebase", "--abort")
        self.expect_success(abort)
        self.expect(abort, self.tracker.git("Show the commit", "rev-parse", "HEAD").stdout == head,
                    "the branch is where it was")
        self.expect_card(abort, PAYMENTS, "# Payment methods\n")

        self.expect_stopped("Publish the plan again", advice)
        self.expect_stopped("Publish without fixing the card", advice)
        self.tracker.edit("Take the task out of the completed sprint", SPRINT,
                          "- [TASK-FOO-0003](../all_tasks/TASK-FOO-0003.md) Charge the customer Assignee:[]\n", "")
        self.tracker.edit("Take the sprint out of the task", CHARGE,
                          "- [SPRINT-FOO-0001](../all_sprints/SPRINT-FOO-0001.md) Backlog [RUNNING]\n", "")
        publish = self.expect_published("Publish the fixed commit and the edit")
        self.expect(publish, self.tracker.git("Show the fixed commit", "log", "-1", "--format=%s", "HEAD~1").stdout
                    == "Plan another task\n", "the fixed commit keeps its message")
        self.expect_card(publish, CHARGE, "# Charge the customer\n")
        self.expect_card(publish, PAYMENTS, "# Payment methods\n")
        self.expect_no_stash(publish)
        self.expect_unlisted(publish, SPRINT, "TASK-FOO-0003")
        self.expect_success(self.tracker.check("Check every card"))

    def test_unreachable_origin(self):
        self.tracker.edit("Rename an epic", PAYMENTS, "# Payments\n", "# Payment methods\n")
        away = self.tracker.origin.with_name("away.git")
        self.tracker.origin.rename(away)
        head = self.tracker.git("Show the commit", "rev-parse", "HEAD").stdout
        publish = self.tracker.publish("Publish without a connection")
        self.expect(publish, publish.returncode != 0, "the publish fails")
        self.expect(publish, self.tracker.git("Show the commit", "rev-parse", "HEAD").stdout == head,
                    "the publish commits nothing")
        self.expect_card(publish, PAYMENTS, "# Payment methods\n")
        away.rename(self.tracker.origin)
        self.expect_published("Publish with the connection back")

    def test_check_reports_a_broken_card_pulled_from_another_clone(self):
        clone = self.clone()
        clone.edit("Link a missing task in the clone", CHARGE, "## Depends on\n",
                   "## Depends on\n- blocks TASK-FOO-0009\n")
        self.expect_success(clone.git("Commit without the hooks", "commit", "-q", "--no-verify", "-a", "-m", "Link"),
                            clone.git("Push the broken card", "push", "-q"),
                            self.tracker.git("Pull the broken card", "pull", "-q", "--rebase"))
        check = self.tracker.check("Check the pulled cards")
        self.expect(check, check.returncode == 1, "the check fails with status 1")
        self.expect(check, f"{Path(CHARGE)}\nline(s): 14 - 14\n- blocks TASK-FOO-0009\nmismatches the pattern: an existing "
                    "card all_tasks/TASK-FOO-0009.md\n" in check.stdout + check.stderr,
                    "the check names the broken card and row")
        self.tracker.edit("Name an existing task, as the check says", CHARGE, "TASK-FOO-0009", "TASK-FOO-0002")
        self.expect_published("Publish the fixed card")
        self.expect_success(self.tracker.check("Check every card"))

    def clone(self):
        """Return a clone of `origin` for Ben Lee with the hooks installed."""
        clone, steps = self.tracker.clone("clone", "Ben Lee")
        self.expect_success(*steps)
        return clone

    def publish_from(self, clone, path, old, new):
        """Replace `old` with `new` in the card `path` of `clone` and publish it from there."""
        clone.edit("Edit a card in the clone", path, old, new)
        publish = clone.publish("Publish from the clone")
        self.expect_success(publish)
        self.expect_pushed(clone, publish)

    def commit(self, path, old, new, message):
        """Replace `old` with `new` in the card `path` and commit every change with `message`, without publishing."""
        self.tracker.edit("Edit a card", path, old, new)
        self.commit_all(message)

    def commit_all(self, message):
        """Commit every new and changed file with `message`, without publishing."""
        self.expect_success(self.tracker.git("Stage the changes", "add", "-A"),
                            self.tracker.git("Commit without publishing", "commit", "-q", "-m", message,
                                             "--date", "2027-01-05T10:00:00Z"))

    def write_card(self, tracker, card_id, title):
        """Write the new epic, task, or sprint `card_id` with `title` in `tracker` from its template."""
        kind = card_id.split("-")[0]
        tracker.copy_template(f"Write {card_id}", kind.lower(), f"all_{kind.lower()}s/{card_id}.md",
                              **{"TITLE": title, f"{kind}_ID": card_id})

    def resolve(self, path, text):
        """Replace the conflict in the card `path`, with its markers, by `text`."""
        card = (self.tracker.repo / "tracking" / path).read_text(encoding="utf-8")
        self.tracker.edit("Resolve the conflict", path,
                          card[card.index("<<<<<<<"):card.index("\n", card.index(">>>>>>>")) + 1], text)

    def move_sprint(self, tracker, sprint_id, source, target):
        """Move the row of `sprint_id` from the FOO sprint list `source` to `target` in `tracker`."""
        lists = tracker.repo / "tracking/projects/FOO/sprints"
        text = (lists / f"{source}.md").read_text(encoding="utf-8")
        row = next(line for line in text.splitlines(True) if f"[{sprint_id}]" in line)
        tracker.edit(f"Take the sprint from {source}", f"projects/FOO/sprints/{source}.md", row, "")
        title = f"# {target.capitalize()}\n"
        tracker.edit(f"Add it to {target}", f"projects/FOO/sprints/{target}.md", title, title + row)

    def expect_stopped(self, purpose, advice):
        """Run `git publish` for `purpose` and expect it to fail with `advice`, without a new commit or a push."""
        before = self.tracker.git("Show origin's master", "ls-remote", "origin", "refs/heads/master").stdout
        publish = self.tracker.publish(purpose)
        self.expect(publish, publish.returncode == 1 and advice in publish.stderr, f"the publish advises {advice}")
        log = self.tracker.git("List the generated commits", "log", "origin/master..", "--format=%s").stdout
        self.expect(publish, "update from" not in log, "the publish commits nothing")
        after = self.tracker.git("Show origin's master", "ls-remote", "origin", "refs/heads/master").stdout
        self.expect(publish, after == before, "the publish pushes nothing")

    def expect_renumbered(self, step, old, new):
        """Expect `step` to report that the card `old` became `new`."""
        self.expect(step, f"fusitask: renumbered {old} to {new}\n" in step.stderr, f"{old} is renumbered to {new}")

    def expect_listed_once(self, step, path, *card_ids):
        """Expect the card `path` to have one row for each of `card_ids` after `step`."""
        card = (self.tracker.repo / "tracking" / path).read_text(encoding="utf-8")
        for card_id in card_ids:
            self.expect(step, card.count(f"- [{card_id}]") == 1, f"{path} lists {card_id} once")

    def expect_no_stash(self, step):
        """Expect no copy of the uncommitted edits to be left in the stash after `step`."""
        self.expect(step, not self.tracker.git("List the stash", "stash", "list").stdout, "the stash is empty")

    def expect_unlisted(self, step, path, card_id):
        """Expect the card `path` not to name `card_id` after `step`."""
        card = (self.tracker.repo / "tracking" / path).read_text(encoding="utf-8")
        self.expect(step, card_id not in card, f"{path} does not name {card_id}")


if __name__ == "__main__":
    unittest.main()
