# Fusitask development

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | PROJECT-TTRACK |
| FIELD_SHORTNAME | TTRACK |
| FIELD_ASSIGNEE | |

## Description
Develop Fusitask and use the embedded `task-tracking/` directory to track its own work. The [technical specification](../../../docs/technical-specification.md) defines the format, and the [roadmap](../../../docs/roadmap.md#milestones) lists the milestones. Milestone A covers the Markdown layout and Python core. Milestone A.1 adds draft normalization ahead of the Git hooks in B.

The [Foundation sprint](../../all_sprints/SPRINT-TTRACK-0001.md) is closed. Its snapshot contains all seven foundation tasks. The [active](sprints/active.md), [backlog](sprints/backlog.md), and [completed](sprints/completed.md) lists link to permanent sprint documents in [all_sprints](../../all_sprints/). Each task has a single editable document in [all_tasks](../../all_tasks/). Update its status there. Edit one end of a relationship, and the commit hook writes the other end.

Run parser and index exercises with `task-tracking/` as the tracking root. Use a temporary copy for malformed data and failure cases. The installable starter is the empty layout under `product/git-store/starter/`.

### Exercise the Python core

Run from the repository root. There is nothing to install.

```sh
PYTHONPATH=product/git-store/fusitask/src python3 -m unittest discover -s tests -p test_live_tracker.py -v
python3 product/git-store/fusitask/src/check_task_tracking.py
```

The live check reads every card in this tracker and verifies that each link and assignee names an existing card. A second check runs `check_task_tracking.py` against a temporary tracker with a missing epic, a missing profile, and a reused comment ID. The scheduling exercise fills the shipped project, task, and sprint templates in a temporary copy of this tracker. It moves the sprint to the active list, adds the task under `### IN_PROGRESS`, and applies the change with `sync_card_changes`. Then it checks the task's status and backlink and the sprint's state and schedule.

Install the hooks once per clone with `python3 product/git-store/install-hooks.py --tracking-root task-tracking`. Each commit then applies your edits to this tracker, writes the cards they update, such as reciprocal link rows, checks the cards that changed, and stages it. To preview those writes without committing, run `python3 product/git-store/fusitask.py --compare` and review the diff.
## Epics

- [EPIC-TTRACK-0001](../../all_epics/EPIC-TTRACK-0001.md) File format and starter checkout
- [EPIC-TTRACK-0002](../../all_epics/EPIC-TTRACK-0002.md) Python document core
- [EPIC-TTRACK-0003](../../all_epics/EPIC-TTRACK-0003.md) Repository index and development checkout
- [EPIC-TTRACK-0004](../../all_epics/EPIC-TTRACK-0004.md) A.1 Validate and normalize draft Markdown
- [EPIC-TTRACK-0005](../../all_epics/EPIC-TTRACK-0005.md) B Commit tracker changes through the Git hooks
  - [EPIC-TTRACK-0006](../../all_epics/EPIC-TTRACK-0006.md) B.1 Read the tracker configuration
  - [EPIC-TTRACK-0007](../../all_epics/EPIC-TTRACK-0007.md) Comments in task and epic cards
  - [EPIC-TTRACK-0009](../../all_epics/EPIC-TTRACK-0009.md) Show epics as a tree in the project card
  - [EPIC-TTRACK-0010](../../all_epics/EPIC-TTRACK-0010.md) Check only the changed cards on commit
- [EPIC-TTRACK-0008](../../all_epics/EPIC-TTRACK-0008.md) Fix the Python code review findings
- [EPIC-TTRACK-0011](../../all_epics/EPIC-TTRACK-0011.md) End-to-end tests of the shipped product
- [EPIC-TTRACK-0012](../../all_epics/EPIC-TTRACK-0012.md) Publish onto the current shared branch
- [EPIC-TTRACK-0013](../../all_epics/EPIC-TTRACK-0013.md) Query the tracker with SQL
## Tasks
- [TASK-TTRACK-0027](../../all_tasks/TASK-TTRACK-0027.md)
- [TASK-TTRACK-0028](../../all_tasks/TASK-TTRACK-0028.md)
- [TASK-TTRACK-0029](../../all_tasks/TASK-TTRACK-0029.md)
- [TASK-TTRACK-0030](../../all_tasks/TASK-TTRACK-0030.md)
- [TASK-TTRACK-0031](../../all_tasks/TASK-TTRACK-0031.md)
- [TASK-TTRACK-0032](../../all_tasks/TASK-TTRACK-0032.md)
- [TASK-TTRACK-0033](../../all_tasks/TASK-TTRACK-0033.md)
- [TASK-TTRACK-0034](../../all_tasks/TASK-TTRACK-0034.md)
- [TASK-TTRACK-0035](../../all_tasks/TASK-TTRACK-0035.md)
- [TASK-TTRACK-0036](../../all_tasks/TASK-TTRACK-0036.md)
- [TASK-TTRACK-0037](../../all_tasks/TASK-TTRACK-0037.md)
- [TASK-TTRACK-0038](../../all_tasks/TASK-TTRACK-0038.md)
- [TASK-TTRACK-0039](../../all_tasks/TASK-TTRACK-0039.md)
- [TASK-TTRACK-0040](../../all_tasks/TASK-TTRACK-0040.md)
- [TASK-TTRACK-0041](../../all_tasks/TASK-TTRACK-0041.md)
- [TASK-TTRACK-0042](../../all_tasks/TASK-TTRACK-0042.md)
- [TASK-TTRACK-0043](../../all_tasks/TASK-TTRACK-0043.md)
- [TASK-TTRACK-0044](../../all_tasks/TASK-TTRACK-0044.md)
- [TASK-TTRACK-0045](../../all_tasks/TASK-TTRACK-0045.md)
- [TASK-TTRACK-0046](../../all_tasks/TASK-TTRACK-0046.md)
- [TASK-TTRACK-0047](../../all_tasks/TASK-TTRACK-0047.md)
- [TASK-TTRACK-0048](../../all_tasks/TASK-TTRACK-0048.md)
- [TASK-TTRACK-0049](../../all_tasks/TASK-TTRACK-0049.md)
- [TASK-TTRACK-0050](../../all_tasks/TASK-TTRACK-0050.md)
- [TASK-TTRACK-0051](../../all_tasks/TASK-TTRACK-0051.md)
- [TASK-TTRACK-0052](../../all_tasks/TASK-TTRACK-0052.md)
- [TASK-TTRACK-0053](../../all_tasks/TASK-TTRACK-0053.md)
- [TASK-TTRACK-0054](../../all_tasks/TASK-TTRACK-0054.md)
- [TASK-TTRACK-0055](../../all_tasks/TASK-TTRACK-0055.md)
- [TASK-TTRACK-0056](../../all_tasks/TASK-TTRACK-0056.md)
- [TASK-TTRACK-0057](../../all_tasks/TASK-TTRACK-0057.md)
- [TASK-TTRACK-0058](../../all_tasks/TASK-TTRACK-0058.md)
- [TASK-TTRACK-0059](../../all_tasks/TASK-TTRACK-0059.md)
- [TASK-TTRACK-0060](../../all_tasks/TASK-TTRACK-0060.md)
- [TASK-TTRACK-0061](../../all_tasks/TASK-TTRACK-0061.md)
- [TASK-TTRACK-0062](../../all_tasks/TASK-TTRACK-0062.md)
- [TASK-TTRACK-0063](../../all_tasks/TASK-TTRACK-0063.md)
- [TASK-TTRACK-0064](../../all_tasks/TASK-TTRACK-0064.md)
- [TASK-TTRACK-0065](../../all_tasks/TASK-TTRACK-0065.md)
- [TASK-TTRACK-0066](../../all_tasks/TASK-TTRACK-0066.md)
- [TASK-TTRACK-0067](../../all_tasks/TASK-TTRACK-0067.md)
- [TASK-TTRACK-0068](../../all_tasks/TASK-TTRACK-0068.md)
- [TASK-TTRACK-0069](../../all_tasks/TASK-TTRACK-0069.md)
- [TASK-TTRACK-0070](../../all_tasks/TASK-TTRACK-0070.md)
- [TASK-TTRACK-0071](../../all_tasks/TASK-TTRACK-0071.md)
- [TASK-TTRACK-0072](../../all_tasks/TASK-TTRACK-0072.md)
- [TASK-TTRACK-0073](../../all_tasks/TASK-TTRACK-0073.md)
- [TASK-TTRACK-0074](../../all_tasks/TASK-TTRACK-0074.md)
- [TASK-TTRACK-0075](../../all_tasks/TASK-TTRACK-0075.md)
- [TASK-TTRACK-0076](../../all_tasks/TASK-TTRACK-0076.md)
- [TASK-TTRACK-0077](../../all_tasks/TASK-TTRACK-0077.md)
- [TASK-TTRACK-0078](../../all_tasks/TASK-TTRACK-0078.md)
- [TASK-TTRACK-0079](../../all_tasks/TASK-TTRACK-0079.md)
- [TASK-TTRACK-0080](../../all_tasks/TASK-TTRACK-0080.md)
- [TASK-TTRACK-0081](../../all_tasks/TASK-TTRACK-0081.md)
- [TASK-TTRACK-0082](../../all_tasks/TASK-TTRACK-0082.md)
- [TASK-TTRACK-0083](../../all_tasks/TASK-TTRACK-0083.md)
- [TASK-TTRACK-0084](../../all_tasks/TASK-TTRACK-0084.md)
- [TASK-TTRACK-0085](../../all_tasks/TASK-TTRACK-0085.md)
- [TASK-TTRACK-0086](../../all_tasks/TASK-TTRACK-0086.md)
- [TASK-TTRACK-0087](../../all_tasks/TASK-TTRACK-0087.md)
- [TASK-TTRACK-0088](../../all_tasks/TASK-TTRACK-0088.md)
- [TASK-TTRACK-0089](../../all_tasks/TASK-TTRACK-0089.md)
- [TASK-TTRACK-0090](../../all_tasks/TASK-TTRACK-0090.md)
- [TASK-TTRACK-0091](../../all_tasks/TASK-TTRACK-0091.md)
- [TASK-TTRACK-0092](../../all_tasks/TASK-TTRACK-0092.md)
- [TASK-TTRACK-0093](../../all_tasks/TASK-TTRACK-0093.md)
- [TASK-TTRACK-0094](../../all_tasks/TASK-TTRACK-0094.md)
- [TASK-TTRACK-0095](../../all_tasks/TASK-TTRACK-0095.md)
- [TASK-TTRACK-0096](../../all_tasks/TASK-TTRACK-0096.md)
- [TASK-TTRACK-0097](../../all_tasks/TASK-TTRACK-0097.md)
- [TASK-TTRACK-0098](../../all_tasks/TASK-TTRACK-0098.md)
- [TASK-TTRACK-0099](../../all_tasks/TASK-TTRACK-0099.md)
- [TASK-TTRACK-0100](../../all_tasks/TASK-TTRACK-0100.md)
- [TASK-TTRACK-0101](../../all_tasks/TASK-TTRACK-0101.md)
- [TASK-TTRACK-0102](../../all_tasks/TASK-TTRACK-0102.md)
- [TASK-TTRACK-0103](../../all_tasks/TASK-TTRACK-0103.md)
- [TASK-TTRACK-0104](../../all_tasks/TASK-TTRACK-0104.md)
- [TASK-TTRACK-0105](../../all_tasks/TASK-TTRACK-0105.md)
