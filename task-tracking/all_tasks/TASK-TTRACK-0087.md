# Move the design documents to docs/

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0087 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

The repository's first page mixes files that every visitor needs with long design documents, and `ideas_to_implement.md` keeps plans apart from the specification's milestones. Move the design documents to `docs/` and put all plans in one roadmap.

### After the move

| Now | After |
| --- | --- |
| `technical-specification.md` | `docs/technical-specification.md` |
| `architecture.md` | `docs/architecture.md` |
| `ideas_to_implement.md`, and the milestones in section 11 of the specification | `docs/roadmap.md` |
| `guides/*.mp4` | Deleted. The README shows the GIFs. |

`README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `LICENSE`, and `AGENTS.md` stay at the root. `product/`, `tests/`, `e2e/`, `guides/`, `tools/`, `skills/`, and `task-tracking/` stay where they are, since scripts, Docker files, and symbolic links use their paths.
### Implementation

1. Move the files with `git mv`. In `docs/roadmap.md`, put the milestones first, then the ideas.
2. Keep the heading of section 11 in the specification with one sentence that links to the roadmap, so links to that heading still work and the other sections keep their numbers.
3. Update the links in `README.md`, `CONTRIBUTING.md`, the `task-tracker` skill, the project card, and the tracker cards: 50 links in 29 tracker files. In the moved documents, make the relative links start from `docs/`. Link the README's "Planned" column to the roadmap.
4. Fix the 28 broken links in the tracker cards. 24 lead to the deleted `python-code-review.md`, and 4 to source files that no longer exist. Keep their text and remove the link.
5. Delete the five MP4 files, their `Output` lines in the tapes, and their mention in `CONTRIBUTING.md`.
### Tests

- Every relative link in the repository's Markdown files leads to a file, except the examples and placeholders in the guides and templates. Check this once with a script. It does not become part of the test suite.
- The unit tests, the end-to-end tests, and the tracker check pass.
### Delivery

The root shows the files a visitor needs first, the plans are in one document, and the checkout is 4 MB smaller.
## Epics
## Depends on
- blocks [TASK-TTRACK-0088](TASK-TTRACK-0088.md) Make it clear how to contribute
- blocks [TASK-TTRACK-0090](TASK-TTRACK-0090.md) Publish the repository and release 0.1.0
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
