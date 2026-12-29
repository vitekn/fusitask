# Architecture

## What one commit does

You edit a card on one side, and the commit brings the other cards into line. For example, change a task's status from `TODO` to `IN_PROGRESS` and run `git commit -a`. The commit also holds each active sprint that lists the task, with its row moved to the `### IN_PROGRESS` group.

Git starts the installed `pre-commit` hook, which calls `pre_commit()` in [`hooks.py`](../product/git-store/fusitask/src/fusitask/hooks.py). It refuses symbolic links, submodules, and unmerged files among the cards, then takes these steps:

1. **Place the new cards.** `place_all_drafts()` in [`drafts.py`](../product/git-store/fusitask/src/fusitask/drafts.py) gives each new epic, task, and sprint the next free number of its project and the matching filename.
2. **Apply the changed cards.** `sync_card_changes()` in [`card_changes.py`](../product/git-store/fusitask/src/fusitask/card_changes.py) takes one changed card at a time, compares it with its version in `HEAD`, and passes each changed field, link list, and title to [`change_observer.py`](../product/git-store/fusitask/src/fusitask/change_observer.py).
3. **Update the cards they link to.** [`sync/dispatch.py`](../product/git-store/fusitask/src/fusitask/sync/dispatch.py) picks the function for each change from the modules beside it: `links.py`, `sprints.py`, `assignee.py`, or `cards.py`. That function edits the related cards in memory. `ObjectStorage.sync()` in [`model/object_storage.py`](../product/git-store/fusitask/src/fusitask/model/object_storage.py) then writes the changed card and the related ones.
4. **Check the result.** `validate_cards()` in [`validate.py`](../product/git-store/fusitask/src/fusitask/validate.py) reads every card that now differs from `HEAD`. It reads all cards before the first commit and after a configuration change.
5. **Stage it.** `pre_commit()` runs `git add` on the tracker's data directories, so the commit holds your edits and the updates together.

A problem in any step stops the commit, and the message names the file to fix. Cards already written stay in the working tree, so fix that file and commit again.

After an upgrade that changes the file format, the first commit skips these steps. [`code_migration/`](../product/git-store/fusitask/src/fusitask/code_migration/__init__.py) rewrites the cards, and the hook stages them.

The rest of this document describes the Python model that these steps use.

## Reading, validating, and writing tracker documents

The Python model represents one Markdown file at three levels. A **card** owns its headings and source text. A **field or value type** knows how to interpret one piece of that text. An **entity** knows which typed members belong together and how to write them back. Loading an entity performs local validation and some normalization in memory. The file changes only when a caller writes it.

The Python classes are the model: each card declares its sections in its `section_structure`, and each entity's constructor builds its typed members. [Python model](../product/git-store/fusitask/src/fusitask/model)

## Reading a card

```mermaid
flowchart TD
    path["all_tasks/TASK-DEMO-0001.md"] --> id["TaskId.from_path()<br/>Validate directory, filename, and ID"]
    id --> store["ObjectStorage.get_object()<br/>Load TaskEntity on a cache miss"]
    store --> card["TaskCard supplies its section structure to Document"]
    card --> source["DocumentText.from_file()<br/>Read text, source line numbers, and change markers"]
    source --> split["extract_unknown_sections()"]
    split -->|Known text including the title| known["create_sections()<br/>Merge repeated headings and fill missing sections"]
    known --> tree["Document.body<br/>Tree of Section objects"]
    split -->|Unknown sections| tree
    tree -->|Custom headings| description["Document moves them under Description"]
    tree -->|Fields section| fields["FieldSection parses one Field per nonblank line"]
```

1. **Identify the file.** Pass a path relative to the tracking root to `create_id_from_path()`. It dispatches by directory to the concrete ID’s `from_path()`, which checks the directory, filename, and ID spelling. For example, `all_tasks/TASK-DEMO-0001.md` produces a `TaskId` with an `id`, directory `path`, and `filename`. Pass the relative ID directly to a store created with the tracking root. The store resolves the physical card path for I/O and checks absolute paths, parent traversal, and symlinks before opening a card or returning a cached entity. `ObjectStorage.get_object(id)` finds the entity class for the ID type in `ENTITY_TYPE_BY_ID`, constructs it, and caches the successful result. Cache keys use the concrete ID type and normalized ID. Use a fresh storage instance to reread a file after an external edit. [Entity IDs](../product/git-store/fusitask/src/fusitask/model/entity_ids.py) · [Object storage](../product/git-store/fusitask/src/fusitask/model/object_storage.py)
2. **Keep the source location.** The entity opens its card, for example `TaskEntity → TaskCard → Document`. `DocumentText.from_file()` reads UTF-8 text as pairs of one-based source line numbers and strings with their line endings. It records changed working-tree line numbers relative to Git `HEAD`, including staged and unstaged edits. New files are marked changed throughout. `ObjectStorage.changed_lines()` supplies the numbers: it lists the changed files of the tracking root once, with `changed_files()` in `git.py`, and asks Git again only for a card passed to `mark_rewritten()`. `sync()`, draft placement, and the workflow migration pass each file they write. Do the same in new code that writes a card while a store is in use. `slice(start, end)` uses zero-based indexes and an exclusive end. Slicing and merging retain original line numbers and change markers. `append()` marks the lines it adds. Pass slices to child parsers so an error deep inside a field can still identify the source line. [Source text and value types](../product/git-store/fusitask/src/fusitask/model/base_types.py)
3. **Build the section tree.** `Document` calls `extract_unknown_sections()` first. It recognizes declared heading names across the structure and reserves the first unmatched heading for a declared `*` key, normally the card title. Headings inside code fences are text, and a section declared with `TEXT_WITH_HEADINGS`, such as a task's `## Comments`, keeps its deeper headings as text. It extracts the remaining unknown headings and their bodies. `create_sections()` parses the retained text recursively, merging repeated headings of the same name in source order and creating empty sections for missing declarations. The structure determines nesting and output heading depth. A `"*"` **value** marks a leaf. The document adds the known sections to `body`, then the unknown ones. By default it moves unknown sections under the title’s `Description` as Markdown text. A card without that target, such as a project sprint list, raises `ParseError` at the first unknown heading. Writing a card uses the line ending of its first line throughout. [Documents and cards](../product/git-store/fusitask/src/fusitask/model/base/document.py) · [Section parsing](../product/git-store/fusitask/src/fusitask/model/base/sections_base.py) · [Headings and code fences](../product/git-store/fusitask/src/fusitask/model/headings.py)

A `Section` keeps its full `body` (including nested source), its own `text` (the content preceding children), and its children in `sections`. Its `structure` lists child names in declared output order. A parser that owns a section’s rows should read `section.text`. Reading the full body there would also consume rows belonging to descendants.

## Validating fields and constructing entities

For a task, the constructor selects the typed field by its normalized name. Each branch below shows the check or default owned by that type.

```mermaid
flowchart TD
    row["Field receives one DocumentText row"] --> name["FieldName<br/>Validate row and name syntax, then uppercase the name"]
    row --> value["FieldValue<br/>Trim the value cell and unescape its pipes"]
    name --> generic["Field keeps both parts and builds field.normalized"]
    value --> generic
    generic --> task["TaskEntity looks up the parsed row by name"]
    task -->|ID row| fid["TaskIdField via IdField<br/>Require FIELD_ID"]
    fid --> tid["TaskId<br/>Normalize spelling, supply TASK- prefix, validate ID"]
    task -->|Status row| fs["TaskStatusField<br/>Require FIELD_STATUS"]
    fs --> status["TaskStatus<br/>Check membership in the task workflow values"]
    task -->|Assignee row| fa["AssigneeField<br/>Require FIELD_ASSIGNEE"]
    fa -->|Nonempty| uid["UserId validates the profile ID syntax"]
    fa -->|Empty| empty["assignee = None"]
    task -->|Row absent| defaults["TaskEntity derives the ID from the path, defaults status to the workflow default,<br/>or supplies an empty assignee."]
```

| Type | Responsibility |
| --- | --- |
| `FieldSection` | Check the table's header and delimiter, then parse each nonblank line below them as a generic `Field` and keep the rows in `parsed_fields`. A repeated field name raises `ParseError` at its line. Changed rows produce debug logs. Every row is parsed regardless of its change marker. |
| `Field`, `FieldName`, `FieldValue` | Parse one table row, splitting at its unescaped pipes and trimming both cells. The name is checked against the field-name pattern and uppercased. The value may be empty, and an escaped pipe in it reads as a pipe. `field_row()` renders the generic row. |
| `EntityText` and scalar types | Keep the source fragment in `original: DocumentText` and its normalized spelling in `normalized: str`. Types such as `DateTime`, `Duration`, and `TaskStatus` enforce their own syntax or allowed values. `has_changes()` reports source change markers. |
| Typed field classes | Accept the generic `Field` and reuse its parsed members. Check the expected field name and interpret the value. `TypedField` checks the name against the class's `model_name`, and `from_value()` builds a row from a value. For example, `TaskIdField` sets `id_type` to `TaskId`, and `IdField` constructs the ID from the value string. `TaskStatusField` passes the source fragment to `TaskStatus`. A typed field owns the meaning of an empty value, such as `AssigneeField.assignee = None`. |
| Concrete entities | Select fields by normalized name, construct typed members, and supply defaults for absent rows. `TaskEntity` derives a missing or empty ID from the file ID, defaults a missing or empty status to the configured workflow default (`TODO` in the starter), and creates an empty assignee field when absent. A draft whose filename gives no ID must supply `FIELD_ID`. Present rows go through their typed validators. |

The project, epic, task, sprint, and user cards expose their `FieldSection` through `get_fields()`. `ProjectEntity` exposes its nested `## Epics` list as `epics`, an `EpicTreeSection`, and derives three `SprintListLink` references from its ID. Following a reference loads the corresponding active, backlog, or completed list entity. Each list entity reads and writes its own Markdown file and keeps its sprint links in order. For example, `SPRINTLIST-FOO-ACTIVE` identifies `projects/FOO/sprints/active.md`. [Fields](../product/git-store/fusitask/src/fusitask/model/fields.py) · [Entities](../product/git-store/fusitask/src/fusitask/model/entities/project_entity.py)

`UserCard` uses the full name as its title. `UserEntity` takes a missing `FIELD_ID` from the exact filename stem and checks a present ID against it. Its `epics` and `tasks` lists come from the corresponding sections. On write, the entity preserves other profile fields and renders both link lists in their current order. [Entities](../product/git-store/fusitask/src/fusitask/model/entities/user_entity.py)

Malformed rows and field names raise `ParseError`, a `ValueError` whose message gives the file, original line range, offending text, and expected pattern. Its attributes keep these parts, and `stack` names the calls that led to it, which only `fusitask.py` prints. Scalar and ID validators can also raise plain `ValueError`. A project without `FIELD_SHORTNAME` raises `ParseError` at its Fields section. [Parse errors](../product/git-store/fusitask/src/fusitask/model/errors.py)

`TaskEntity` reads `## Depends on` into `depends_on`, a list of `TaskRelationshipLink` objects. A bare task link denotes `is blocked by`. On write, the entity rebuilds the section in list order with the normalized relationship, the target's relative path, and its current title. [Entities](../product/git-store/fusitask/src/fusitask/model/entities/task_entity.py)

Under `## Sprints`, `TaskCard` uses `LinkListSection` with `SprintLink` rows for `### Active`, `### Completed`, and `### Backlog`. `TaskEntity` exposes these as `active_sprints`, `completed_sprints`, and `backlog_sprints`. On write, each link stays in its assigned list and renders with the sprint's relative path, title, and state. [Entities](../product/git-store/fusitask/src/fusitask/model/entities/task_entity.py)

`SprintEntity` reads each `### <status>` group under `## Tasks` into `groups`, a dictionary from status to a list of `InSprintTaskLink` objects. `SprintCard` declares `## Tasks` as `HeadingGroups`, so it keeps every written group heading, then adds the missing workflow values. `groups` follows that order. On write, a running sprint orders the groups by its project's `project_sprint_order()`, then any other group; a backlog sprint keeps `groups` order; and a completed sprint writes only the groups its card has. Each list is rendered with the target task's relative path and title and the link's assignee marker. [Entities](../product/git-store/fusitask/src/fusitask/model/entities/sprint_entity.py)

`EpicEntity` reads `## Linked epics` into `linked_epics` and preserves their order on write. `EpicRelationshipLink` uses the same relationship keywords as task links. For example, `blocked EPIC-FOO-0002` renders as `- is blocked by [EPIC-FOO-0002](EPIC-FOO-0002.md) Pilot rollout` when the target heading is `Pilot rollout`. Existing child links keep their bare link form. [Links](../product/git-store/fusitask/src/fusitask/model/links/epic_relationship_link.py)

## What reaches disk

Each entity's `write()` first calls `check()`, which `validate_cards()` also calls for every card, or for the cards a commit changed. `SprintEntity.check()` checks the schedule and rejects a group that is not a workflow value in an open or running sprint. `validate_cards()` also requires each row of a running sprint to sit under its task's status. Backlog and closed sprints may leave all three schedule fields empty. A running sprint or any sprint with a schedule must supply at least two values. The invariant is `end = start + duration`, with a whole-second duration. Active and backlog schedules use a positive duration. Completed sprints can use `PT0S` when start and end coincide. Two populated fields determine the missing or empty third field. Three populated fields must agree, including when just one row has been edited. An incomplete required or inconsistent schedule raises `ParseError` before the file is written.

```mermaid
flowchart TD
    typed["TaskIdField built from the draft ID demo-0001"]
    typed -->|entity_id| semantic["TaskId.id<br/>TASK-DEMO-0001"]
    typed -->|Inherited row spelling| spelling["field.normalized<br/>| FIELD_ID | demo-0001 |"]
    writer["TaskEntity.write()<br/>Select ID, assignee, status in order"] --> append["FieldSection.set_fields()<br/>Append the typed rows, then the unmodeled rows"]
    spelling -->|Text used for the ID row| append
    append --> fields["Fields section.text"]
    fields --> render["Section.normalize()<br/>Render heading, own text, then children in declared order"]
    render --> document["Document.normalize()<br/>Collect rendered roots in document.normalized"]
    document --> disk["Document.write()<br/>Write the rendered Markdown to the card file"]
```

For a task stored at `all_tasks/TASK-DEMO-0001.md`, consider these two input rows and an omitted assignee.

```markdown
| Name | Value |
| --- | --- |
|field_id|demo-0001|
|field_status|TODO|
```

The typed ID is `TASK-DEMO-0001`. The generic ID row still holds the spelling `demo-0001`. On the first `TaskEntity.write()`, the Fields section becomes

```markdown
| Name | Value |
| --- | --- |
| FIELD_ID | demo-0001 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | TODO |
```

The task writer passes its members, in its chosen order, to `FieldSection.set_fields()`. It rewrites the section as a table of each member's **`field.normalized`**, then the parsed rows the entity does not model. A new normalizer that changes a typed value must also supply the spelling the field will emit. Computing the typed ID alone leaves the original value spelling in the row.

Next, `Section.normalize()` renders the heading at its structural depth, its own text, and its children in declared order. `Document.normalize()` collects the rendered root sections. `Document.write()` replaces the file with that string. Calling `Document.write()` directly requires rendering first. Each render replaces `Document.normalized`.

## Where to implement a missing rule

- **A value or field rule** belongs in the smallest type with enough information. For a new field, reuse `Field` for row syntax, check its name in the typed field, and validate its value in the scalar type. Handle whether the row may be omitted in the entity. Wire the member into both construction and write order. An ID matching its own grammar still needs a separate entity-level check to establish that it matches the file ID.
- **Draft date and period forms** live in `model/date_forms.py`. An entity passes a changed row's value to `resolve_date()` or `resolve_period()` with the store's `reference_time`, and the scalar type then validates the canonical result. [Date forms](../product/git-store/fusitask/src/fusitask/model/date_forms.py)
- **A section rule** belongs alongside the section it interprets. Declare its position in the card’s `section_structure`, then use its source slices to parse entries, following the `FieldSection` pattern. A section with one link per row is a `LinkListSection` with the link class that parses its rows. A project's `## Epics` is an `EpicTreeSection`, which finds list items with `list_items()` and keeps the text between them. Each `EpicTreeLink` in it holds its `parent` and its line range in the section's text, and `normalize()` rewrites only the rows' first lines. `EpicTreeSection.place()` moves a row with its nested lines under another row and parses the text again. Pass the entity’s `EntityStore` through the card and section to each link. A parsed `EntityLink` keeps a tracker-relative ID and uses the source card’s store to load the target from the same checkout. Its Markdown destination is relative to the containing document. Links to the same ID share the entity in `ObjectStorage`’s cache. Call `normalize()` on a `TaskLink` or `SprintLink` to read the target and render the link with its title and, for sprints, its state. [Link type](../product/git-store/fusitask/src/fusitask/model/base/links_base.py)
- **A rule involving other documents** belongs in `fusitask/sync/`. `card_changes.py` compares each changed card with its committed version and passes each difference to `EntityChangeDispatcher`. It first calls `on_field_changed()`, `on_links_changed()`, `on_title_changed()` or `on_card_added()` on the working entity. `Entity` logs the change there and edits only its own card: the class's `field_handlers` table covers rows such as `FIELD_ID`, and a field without a handler goes to the entity's `CustomFields`. The dispatcher then calls `sync/dispatch.py`, whose tables hold the function for each entity class and field, link section, title, or new card; a link key ending in `/*` matches every heading under a section. The functions are in `links.py` for task and epic links and the nesting of project epic rows, `sprints.py` for task statuses, sprint membership, and sprint states, `assignee.py` for profiles and sprint rows, and `cards.py` for titles, new cards, and the place of an epic in its project's tree. The `sync` package imports the entities, and no entity module imports another or `sync`. A function loads related cards through the functions in `entities/lookup.py`, which give the type checker the concrete entity class, and updates their entities. `sync_card_changes()` then writes every card it loaded. Before comparing, it runs `migration.py` when the working `configVersion` is above `HEAD`'s: `plan_workflow_migration()` composes the `migrations` steps into one status map, `migrate_workflow()` rewrites the affected tasks, open and running sprints, and project orders, and the committed side of each comparison is mapped the same way. A tracker that `HEAD` holds at an older code version never gets this far: `migrate_code_version()` in `code_migration/` runs the missing steps on the files as text, and the commit does nothing else. For example, a task status change goes through `sync_task_status()`, which checks the workflow transition and moves the task's row to the matching group in each active sprint. [Card changes](../product/git-store/fusitask/src/fusitask/card_changes.py) · [Dispatch](../product/git-store/fusitask/src/fusitask/sync/dispatch.py)
- **Verify the whole path.** Use a disposable tracking root for read → inspect typed member → write → reload. Check the emitted Markdown as well as the typed result, and exercise an invalid input at its original line. On the live `task-tracking/` checkout, `fusitask.py --compare` applies changed cards: it writes each one with the cards its handlers update. `check_task_tracking.py` validates every card without writing. Without options, `fusitask.py` loads every card, including the project sprint lists, and calls its entity's `write()`. [Command line](../product/git-store/fusitask.py) · [Validator](../product/git-store/fusitask/src/check_task_tracking.py)
