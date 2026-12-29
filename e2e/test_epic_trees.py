"""Build and change epic trees from the epic cards and from the project's list, as "Epic trees" in `docs/format.md`
describes."""

from pathlib import Path
import unittest

from harness import E2ETestCase


PROJECT = "projects/FOO/readme.md"
CHECKOUT = "all_epics/EPIC-FOO-0001.md"
PAYMENTS = "all_epics/EPIC-FOO-0002.md"
REFUNDS = "all_epics/EPIC-FOO-0003.md"
INVOICES = "all_epics/EPIC-FOO-0004.md"
SHIPPING = "all_epics/EPIC-BAR-0001.md"


def tree(*rows):
    """Return the project list rows for `rows`, each an epic's indentation, number, and title, such as
    `  FOO-0002 Payments`."""
    lines = []
    for row in rows:
        number, title = row.split(maxsplit=1)
        indent = row[:row.index(number)]
        lines.append(f"{indent}- [EPIC-{number}](../../all_epics/EPIC-{number}.md) {title}\n")
    return "".join(lines)


def child(number):
    """Return the `## Linked epics` row for the child epic `number`."""
    return f"- [EPIC-{number}](EPIC-{number}.md)\n"


def parent(number, title):
    """Return the `## Linked epics` row for the parent epic `number` with `title`."""
    return f"- has parent [EPIC-{number}](EPIC-{number}.md) {title}\n"


class EpicTreeTests(E2ETestCase):
    def setUp(self):
        """Publish the seeded cards and the epics `EPIC-FOO-0003` Refunds, `EPIC-FOO-0004` Invoices, and
        `EPIC-BAR-0001` Shipping."""
        super().setUp()
        self.expect_success(*self.tracker.set_up(), *self.tracker.seed())
        for path, epic_id, title in ((REFUNDS, "EPIC-FOO-0003", "Refunds"), (INVOICES, "EPIC-FOO-0004", "Invoices"),
                                     (SHIPPING, "EPIC-BAR-0001", "Shipping")):
            self.tracker.copy_template(f"Write {path}", "epic", path, TITLE=title, EPIC_ID=epic_id)
        self.expect_published("Publish the epics")

    def test_children_and_title_from_the_epic(self):
        self.add_links("Give the epic three children", CHECKOUT, "EPIC-FOO-0002", "EPIC-FOO-0003", "EPIC-BAR-0001")
        publish = self.expect_published("Publish the parent")
        self.expect_tree(publish, "FOO-0001 Checkout", "  FOO-0002 Payments", "  FOO-0003 Refunds", "FOO-0004 Invoices")
        self.expect_card(publish, "projects/BAR/readme.md", f"## Epics\n{tree('BAR-0001 Shipping')}## Tasks\n")
        self.expect_links(publish, CHECKOUT, child("FOO-0002"), child("FOO-0003"), child("BAR-0001"))
        for path in (PAYMENTS, REFUNDS, SHIPPING):
            self.expect_links(publish, path, parent("FOO-0001", "Checkout"))

        self.tracker.edit("Rename the parent", CHECKOUT, "# Checkout\n", "# Purchase\n")
        publish = self.expect_published("Publish the new title")
        self.expect_tree(publish, "FOO-0001 Purchase", "  FOO-0002 Payments", "  FOO-0003 Refunds", "FOO-0004 Invoices")
        for path in (PAYMENTS, REFUNDS, SHIPPING):
            self.expect_links(publish, path, parent("FOO-0001", "Purchase"))
        self.expect_success(self.tracker.check("Check every card"))

    def test_rows_moved_in_the_project(self):
        flat = ("FOO-0001 Checkout", "FOO-0002 Payments", "FOO-0003 Refunds", "FOO-0004 Invoices")
        nested = ("FOO-0001 Checkout", "  FOO-0002 Payments", "    FOO-0004 Invoices", "FOO-0003 Refunds")
        publish = self.move_rows("Nest two rows", flat, nested)
        self.expect_links(publish, CHECKOUT, child("FOO-0002"))
        self.expect_links(publish, PAYMENTS, parent("FOO-0001", "Checkout"), child("FOO-0004"))
        self.expect_links(publish, INVOICES, parent("FOO-0002", "Payments"))

        moved = ("FOO-0001 Checkout", "  FOO-0002 Payments", "FOO-0003 Refunds", "  FOO-0004 Invoices")
        publish = self.move_rows("Move a row to another parent", nested, moved)
        self.expect_links(publish, PAYMENTS, parent("FOO-0001", "Checkout"))
        self.expect_links(publish, REFUNDS, child("FOO-0004"))
        self.expect_links(publish, INVOICES, parent("FOO-0003", "Refunds"))

        lifted = ("FOO-0001 Checkout", "  FOO-0002 Payments", "FOO-0003 Refunds", "FOO-0004 Invoices")
        publish = self.move_rows("Lift a row to the top level", moved, lifted)
        self.expect_links(publish, REFUNDS)
        self.expect_links(publish, INVOICES)

        swapped = ("FOO-0002 Payments", "  FOO-0001 Checkout", "FOO-0003 Refunds", "FOO-0004 Invoices")
        publish = self.move_rows("Swap the parent and its child", lifted, swapped)
        self.expect_links(publish, CHECKOUT, parent("FOO-0002", "Payments"))
        self.expect_links(publish, PAYMENTS, child("FOO-0001"))
        self.expect_success(self.tracker.check("Check every card"))

    def test_second_parent(self):
        self.add_links("Give the epic a child", CHECKOUT, "EPIC-FOO-0002")
        self.expect_published("Publish the parent")
        self.add_links("Give the child a second parent", INVOICES, "EPIC-FOO-0002")
        self.expect_refused("Publish the second parent", INVOICES, 12,
                            "one parent for EPIC-FOO-0002, which EPIC-FOO-0001 still lists as its child")
        self.tracker.edit("Remove the child from the parent the message names", CHECKOUT, child("FOO-0002"), "")
        publish = self.expect_published("Publish the move")
        self.expect_tree(publish, "FOO-0001 Checkout", "FOO-0003 Refunds", "FOO-0004 Invoices", "  FOO-0002 Payments")
        self.expect_links(publish, CHECKOUT)
        self.expect_links(publish, INVOICES, child("FOO-0002"))
        self.expect_links(publish, PAYMENTS, parent("FOO-0004", "Invoices"))
        self.expect_success(self.tracker.check("Check every card"))

    def test_cycle_through_another_project(self):
        self.add_links("Give the epic a child in the other project", CHECKOUT, "EPIC-BAR-0001")
        self.expect_published("Publish the parent")
        self.add_links("Make the parent a child of its child", REFUNDS, "EPIC-FOO-0001")
        self.expect_published("Publish the grandparent")
        self.add_links("Close a cycle", SHIPPING, "EPIC-FOO-0003")
        self.expect_refused("Publish the cycle", SHIPPING, 12,
                            "an epic tree without a cycle, but EPIC-FOO-0003 is above EPIC-BAR-0001")
        self.tracker.edit("Link an epic that is not above, as the message says", SHIPPING, "- EPIC-FOO-0003\n",
                          "- EPIC-FOO-0004\n")
        publish = self.expect_published("Publish the fixed child")
        self.expect_links(publish, SHIPPING, child("FOO-0004"), parent("FOO-0001", "Checkout"))
        self.expect_links(publish, INVOICES, parent("BAR-0001", "Shipping"))
        self.expect_success(self.tracker.check("Check every card"))

    def test_unknown_role(self):
        self.add_links("Link an epic with an unknown role", CHECKOUT, "depends on EPIC-FOO-0002")
        self.expect_refused("Publish the link", CHECKOUT, 12,
                            "one epic relationship before the epic ID: has parent, is blocked by, blocks, duplicates, "
                            "is duplicated by, clones, is cloned by, relates to, or none for a child")
        self.tracker.edit("Write a role the message names", CHECKOUT, "- depends on", "- is blocked by")
        publish = self.expect_published("Publish the fixed link")
        self.expect_links(publish, CHECKOUT, "- is blocked by [EPIC-FOO-0002](EPIC-FOO-0002.md) Payments\n")
        self.expect_links(publish, PAYMENTS, "- blocks [EPIC-FOO-0001](EPIC-FOO-0001.md) Checkout\n")
        self.expect_success(self.tracker.check("Check every card"))

    def test_note_between_rows(self):
        self.add_links("Give the epic a child", CHECKOUT, "EPIC-FOO-0002")
        self.expect_published("Publish the parent")
        self.tracker.edit("Write an unindented note above the child", PROJECT, tree("  FOO-0002 Payments"),
                          "\nPayments come first.\n\n" + tree("  FOO-0002 Payments"))
        self.expect_refused("Publish the note", PROJECT, 17, "indent the lines above it to the rows around them")
        self.tracker.edit("Indent the note, as the message says", PROJECT, "\nPayments come first.\n",
                          "\n  Payments come first.\n")
        publish = self.expect_published("Publish the indented note")
        self.expect_card(publish, PROJECT, tree("FOO-0001 Checkout") + "\n  Payments come first.\n\n"
                         + tree("  FOO-0002 Payments", "FOO-0003 Refunds", "FOO-0004 Invoices"))
        self.expect_links(publish, PAYMENTS, parent("FOO-0001", "Checkout"))
        self.expect_success(self.tracker.check("Check every card"))

    def test_check_reports_a_flat_list_committed_without_the_hooks(self):
        self.add_links("Give the first epic a child", CHECKOUT, "EPIC-FOO-0002")
        self.add_links("Give the third epic a child", REFUNDS, "EPIC-FOO-0004")
        self.expect_published("Publish the parents")
        nested = tree("FOO-0001 Checkout", "  FOO-0002 Payments", "FOO-0003 Refunds", "  FOO-0004 Invoices")
        flat = tree("FOO-0001 Checkout", "FOO-0002 Payments", "FOO-0003 Refunds", "FOO-0004 Invoices")
        self.tracker.edit("Flatten the list", PROJECT, nested, flat)
        self.expect_success(self.tracker.git("Commit without the hooks", "commit", "-q", "--no-verify", "-a", "-m",
                                             "Flatten the list"))
        check = self.tracker.check("Check the flat list")
        self.expect(check, check.returncode == 1, "the check fails")
        output = check.stdout + check.stderr
        self.expect(check, "21 cards, 2 diagnostics" in output, "the check reports only the two misplaced rows")
        for line, row, message in (
            (14, "FOO-0002 Payments", "a row nested under EPIC-FOO-0001, the parent of EPIC-FOO-0002"),
            (16, "FOO-0004 Invoices", "a row nested under EPIC-FOO-0003, the parent of EPIC-FOO-0004"),
        ):
            self.expect(check, f"{Path(PROJECT)}\nline(s): {line} - {line}\n{tree(row)}mismatches the pattern: "
                        f"{message}\n"
                        in output, f"the check reports line {line}: {message}")
        self.tracker.edit("Nest the rows, as the check says", PROJECT, flat, nested)
        self.expect_published("Publish the nested list")
        self.expect_success(self.tracker.check("Check the nested list"))

    def add_links(self, purpose, path, *links):
        """Add `links`, each a bare epic ID after its role if any, first under `## Linked epics` of the epic card
        `path`, for `purpose`."""
        self.tracker.edit(purpose, path, "## Linked epics\n",
                          "## Linked epics\n" + "".join(f"- {link}\n" for link in links))

    def move_rows(self, purpose, old, new):
        """Replace the project's `tree()` rows `old` with `new` for `purpose`, publish, expect them kept as written,
        and return the publish step."""
        self.tracker.edit(purpose, PROJECT, tree(*old), tree(*new))
        publish = self.expect_published(f"{purpose}: publish")
        self.expect_tree(publish, *new)
        return publish

    def expect_tree(self, step, *rows):
        """Expect the `## Epics` of project `FOO` to hold exactly the `tree()` rows `rows` after `step`."""
        self.expect_card(step, PROJECT, f"## Epics\n{tree(*rows)}## Tasks\n")

    def expect_links(self, step, path, *rows):
        """Expect the `## Linked epics` of the epic card `path` to hold exactly `rows` after `step`."""
        self.expect_card(step, path, f"## Linked epics\n{''.join(rows)}## Tasks\n")


if __name__ == "__main__":
    unittest.main()
