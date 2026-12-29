# Read epic lists and link paths without markdown-it-py

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0083 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

The product needs `markdown-it-py`, and `mdurl` through it, for two calls: `parseLinkDestination()` in `model/base/links_base.py` and `MarkdownIt().parse()` in `model/sections/epic_tree_section.py`. Because of them, each user installs a package before the hooks work, and the README's `pip install` fails on systems that manage their own Python packages, such as Debian 12. Replace both calls with code in `ttrack_git` and remove the dependency.

### Implementation

1. In `links_base.py`, match the link path in `_written_destination()` with a regular expression. The path is directly followed by `)` and is either in angle brackets, `<path>`, or bare, without spaces, parentheses, or angle brackets. In both, a backslash before ASCII punctuation stands for that character, as in `Ana\_Silva.md`. Any other text gives None, as an invalid destination does today. `_resolve_path()` stays as it is.
2. Add `model/list_items.py` with `list_items(text: DocumentText)`. For each list item, in written order, it returns the index of its first line, the index after its last line, and its depth, 0 for the top level. The [list rules](#list-rules) define an item.
3. In `EpicTreeSection._parse()`, take the items from `list_items()` and use the depth to find the enclosing item in `parents`. Keep `EpicTreeLink`, `text_column`, `place()`, `check()`, and `normalize()` as they are.
4. Remove `dependencies` from `product/git-store/pyproject.toml`, and the `pip install` of the parser from `e2e/Dockerfile` and `guides/Dockerfile`, with `python3-pip` in the latter.
5. Remove the parser from the setup steps in `README.md`, `product/tracker-repo/README.md`, and `CONTRIBUTING.md`.
6. Replace `MarkdownIt` with `list_items()` in `architecture.md`. In "Epic trees" of the starter's `docs/format.md` and of `technical-specification.md`, say that rows in code blocks and HTML comments are ignored and that other HTML is read as text.
### List rules

Count columns from the start of the line, with tab stops every four columns. Keep a stack of the open items, each with the column where its text starts.

- An item starts with `-`, `+`, `*`, or one to nine digits and `.` or `)`, followed by a space, a tab, or the end of the line. Its text starts after the one to four columns of space that follow. After five or more, or in an empty item, it starts one column after the marker.
- A line is inside each open item whose text column it reaches, and closes the others. Plain text directly below a paragraph continues it and closes nothing.
- A line four or more columns past the text of the innermost item it is inside starts no item. Directly below a paragraph it continues the paragraph; otherwise it is code.
- Directly below a paragraph in the same item, an empty item and a number other than 1 are text. Below a quote, they start an item.
- Lines in a fenced code block or an HTML comment start no item. Both also end where the item that contains them ends.
- A blank line, a heading, a thematic break such as `---`, a fence, and a comment end a paragraph. So does a line of only `=` or only `-` directly below a paragraph in the same item, which underlines it as a heading.
- A line that starts with `>` begins a quote and closes the items it is not inside. Plain text directly below continues the quote.
- A blank line directly after an empty item closes that item.
- The text of an item can open a fenced code block or an HTML comment, or be a heading, a thematic break, or a quote, as if it stood on its own line. A second marker there, as in `- - EPIC-FOO-0001`, is part of the item's text.
### Tests

- The existing epic tree and link tests pass unchanged.
- In `tests/test_model_types.py`, these keep the nesting that Markdown renders: a fence inside a nested item, a fence cut off by the end of its item, a row in a multi-line HTML comment, a row indented as code after a blank line, a note directly below a row, a row numbered 2 directly below a note, a quote, and an underlined heading, and an empty item with and without a blank line after it.
- `written_path()` resolves the paths that `relative_link_path()` writes, including percent-encoded names, and the same paths in angle brackets or with an escaped underscore. It returns `""` for a path followed by a title.
- In `tests/test_imports.py`, every module of `ttrack_git` imports only the standard library and `ttrack_git`.
- The end-to-end suite passes in its image, which then holds only Python and Git.
- Before removing the dependency, compare `EpicTreeSection` on random lists with both readers. Explain each difference in a list that `check()` accepts by the notes below.
### Delivery

A tracker needs only Git and Python 3.10 or newer. Setup has no `pip install` step, and the scripts run with any Python on `PATH`. An upgraded tracker needs no change, and the file format and `CONFIG/code-version` stay the same.
### Notes

- `EpicTreeSection` was compared with its earlier version, which used `markdown-it-py`, on 132,000 random lists with notes, code blocks, quotes, headings, and comments. The parser version accepted 43,000 of them. Six lists differ, all with rows indented by odd widths of three to five columns. In four, a row ends at another line, and in two, `check()` gives another result. No epic got another parent. The link pattern gave the same card for all 71,000 random link paths that lead to one.
- Accepted differences, each rare in an epic list: a row directly below an HTML tag such as `<div>` counts as a row, a number other than 1 directly below a link definition such as `[a]: b` does not, and `- - EPIC-FOO-0001` is one row instead of a repeated one.
## Epics
## Depends on
- relates to [TASK-TTRACK-0084](TASK-TTRACK-0084.md) Rename the product to Fusitask and put its mission in the README
- blocks [TASK-TTRACK-0090](TASK-TTRACK-0090.md) Publish the repository and release 0.1.0
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
