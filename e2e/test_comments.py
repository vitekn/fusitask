"""Write, copy, and edit comments as "Add a comment" in `docs/workflows.md` shows, and try to remove committed ones."""

from datetime import datetime, timezone
import re
import unittest

from harness import E2ETestCase


ADDRESS = "all_tasks/TASK-FOO-0001.md"
POSTCODE = "all_tasks/TASK-FOO-0002.md"
START = "## Comments\n<!-- ### COMMENT -->\n"
DRAFT = "### COMMENT\nThe address check needs the postcode first.\n"
DRAFT_RECORD = ("Ana Silva", "The address check needs the postcode first.")
OLD_UUID = "11111111-1111-4111-8111-111111111111"
OLD = f"### COMMENT-{OLD_UUID}\n\n_**Ben Lee** / 2026-01-05T10:00:00Z_\n\nCheck the format too.\n"
OLD_RECORD = ("Ben Lee", "Check the format too.")
_RECORD = re.compile(r"### COMMENT-([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\n\n"
                     r"_\*\*(.+)\*\* / (\S+)_\n\n(.+)\n(?:\n(?=#)|\Z)")


class CommentTests(E2ETestCase):
    def setUp(self):
        """Set up the shipped tracker and publish the seeded cards."""
        super().setUp()
        self.expect_success(*self.tracker.set_up(), *self.tracker.seed())

    def test_draft_without_an_account(self):
        self.expect_success(self.tracker.git("Forget the account", "config", "--unset", "fusitask.account"))
        self.add_comment("Write a draft", ADDRESS, DRAFT)
        self.expect_refused("Publish the draft", ADDRESS, 20,
                            "Set fusitask.account to your account ID to fill this draft: git config fusitask.account <ID>")
        self.expect_success(self.tracker.git("Set the account, as the message says", "config", "fusitask.account",
                                             "Ana_Silva"))
        before = datetime.now(timezone.utc).replace(microsecond=0)
        publish = self.expect_published("Publish the draft again")
        after = datetime.now(timezone.utc)
        (_, time), = self.expect_comments(publish, ADDRESS, DRAFT_RECORD)
        self.expect(publish, before <= datetime.strptime(time, "%Y-%m-%dT%H:%M:%S%z") <= after,
                    "the draft gets the time of the commit")
        self.expect_success(self.tracker.check("Check every card"))

    def test_draft_moves_after_older_records(self):
        self.add_comment("Write a full record by hand", ADDRESS, OLD)
        publish = self.expect_published("Publish the record")
        old, = self.expect_comments(publish, ADDRESS, OLD_RECORD)
        self.expect(publish, old[0] != OLD_UUID and old[1] == "2026-01-05T10:00:00Z",
                    "the record gets a new UUID and keeps its time")
        self.add_comment("Write a draft above the record", ADDRESS, DRAFT + "\n")
        publish = self.expect_published("Publish the draft")
        first, second = self.expect_comments(publish, ADDRESS, OLD_RECORD, DRAFT_RECORD)
        self.expect(publish, first == old and second[0] != old[0],
                    "the committed record keeps its UUID and time, and the draft gets its own UUID")
        self.expect_success(self.tracker.check("Check every card"))

    def test_record_copied_to_another_task(self):
        self.add_comment("Write a record", ADDRESS, OLD)
        publish = self.expect_published("Publish the record")
        source, = self.expect_comments(publish, ADDRESS, OLD_RECORD)
        self.add_comment("Copy the committed record to another task", POSTCODE, OLD.replace(OLD_UUID, source[0]))
        publish = self.expect_published("Publish the copy")
        copy, = self.expect_comments(publish, POSTCODE, OLD_RECORD)
        self.expect(publish, copy[0] != source[0] and copy[1] == source[1],
                    "the copy gets its own UUID and keeps its time")
        kept, = self.expect_comments(publish, ADDRESS, OLD_RECORD)
        self.expect(publish, kept == source, "the copied record keeps its UUID")
        self.expect_success(self.tracker.check("Check every card"))

    def test_edited_body_keeps_its_record(self):
        self.add_comment("Write a draft", ADDRESS, DRAFT)
        publish = self.expect_published("Publish the draft")
        written = self.expect_comments(publish, ADDRESS, DRAFT_RECORD)
        self.tracker.edit("Edit the committed body", ADDRESS, "needs the postcode first", "needs the country first")
        publish = self.expect_published("Publish the edited body")
        edited = self.expect_comments(publish, ADDRESS, ("Ana Silva", "The address check needs the country first."))
        self.expect(publish, edited == written, "the edited comment keeps its UUID and time")
        self.expect_success(self.tracker.check("Check every card"))

    def test_committed_record_cannot_be_removed_or_renumbered(self):
        self.add_comment("Write two comments", ADDRESS, OLD + "\n" + DRAFT)
        publish = self.expect_published("Publish the comments")
        (uuid, _), _ = self.expect_comments(publish, ADDRESS, OLD_RECORD, DRAFT_RECORD)
        committed = OLD.replace(OLD_UUID, uuid)
        for purpose, old, new in (("Delete the first record", committed + "\n", ""),
                                  ("Change the first record's UUID", f"COMMENT-{uuid}", f"COMMENT-{OLD_UUID}")):
            self.tracker.edit(purpose, ADDRESS, old, new)
            self.expect_refused(f"{purpose}: publish", ADDRESS, 18,
                                f"## Comments\nmismatches the pattern: the record ### COMMENT-{uuid}, as in the "
                                "committed card")
            self.expect_success(self.tracker.git("Bring back the committed card, as the message says", "restore",
                                                 "--source=HEAD", "--staged", "--worktree", f"tracking/{ADDRESS}"))
            status = self.tracker.git("Show the changed files", "status", "--porcelain")
            self.expect(status, status.stdout == "", "the restored card leaves nothing to publish")
        self.expect_success(self.tracker.check("Check every card"))

    def test_agent_signs_its_own_draft(self):
        self.tracker.copy_template("Write the agent's profile", "user", "all_users/Claude_Code.md",
                                   FULL_NAME="Claude Code", USER_ID="Claude_Code")
        self.tracker.edit("Assign the task to the agent", ADDRESS, "| FIELD_ASSIGNEE | |",
                          "| FIELD_ASSIGNEE | Claude_Code |")
        self.add_comment("Write the agent's draft", ADDRESS, DRAFT)
        publish = self.tracker.git("Publish as the agent", "-c", "fusitask.account=Claude_Code", "publish")
        self.expect_success(publish)
        self.expect_pushed(self.tracker, publish)
        self.expect_comments(publish, ADDRESS, ("Claude Code", DRAFT_RECORD[1]))
        self.expect_card(publish, "all_users/Claude_Code.md", "## Tasks\n- [TASK-FOO-0001]")
        self.add_comment("Write a draft without naming an account", POSTCODE, DRAFT)
        publish = self.expect_published("Publish the draft with the clone's account")
        self.expect_comments(publish, POSTCODE, DRAFT_RECORD)
        self.expect_success(self.tracker.check("Check every card"))

    def add_comment(self, purpose, path, comment):
        """Write `comment` first under `## Comments` of the card `path`, below the template line, for `purpose`."""
        self.tracker.edit(purpose, path, START, START + comment)

    def expect_comments(self, step, path, *records):
        """Expect the comments of the card `path` to be exactly `records`, each an author and a one-line body, in order
        after `step`. Return the UUID and time of each."""
        card = (self.tracker.repo / "tracking" / path).read_text(encoding="utf-8")
        comments = card.partition(START)[2]
        found = _RECORD.findall(comments)
        self.expect(step, _RECORD.sub("", comments) == "" and [(author, body) for _, author, _, body in found]
                    == list(records), f"{path} holds exactly the comments {records}")
        return [(uuid, time) for uuid, _, time, _ in found]


if __name__ == "__main__":
    unittest.main()
