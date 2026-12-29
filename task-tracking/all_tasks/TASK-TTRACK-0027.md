# Reorganize field rules, sprint groups, and card checks for configured values

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0027 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

[TASK-TTRACK-0028](TASK-TTRACK-0028.md), [TASK-TTRACK-0019](TASK-TTRACK-0019.md), and [TASK-TTRACK-0020](TASK-TTRACK-0020.md) take the task workflow, sprint groups, and custom fields from configuration. The model hard-codes these values in several places and splits each rule between constructors, change handlers, `write()`, and `validate_cards`. This task moves that code to the places those tasks extend, so each becomes a small change. Card behavior does not change, except for one sprint sync fix.

### Findings

- **Field rows.** Each entity constructor repeats "parse the row if present, otherwise build a default" for every modeled field, and `normalize()` repeats the field order in `set_fields([...])`. `FieldSection.set_fields` writes the rows an entity does not model unchecked. Task 20 would add a custom field check, creation defaults, and a required check by hand to three entities.
- **Status values.** `TaskStatus` and `TaskStatusField` default to `base_types._TASK_STATUS_VALUES`. `TaskStatusField.fromStatus()` runs without values in `TaskEntity.__init__`, in `TaskEntity.on_field_changed`, and twice in `SprintEntity.on_links_changed`. `TaskEntity` writes `"TODO"` twice. `configuration._BUILT_IN_TASK_STATUS` builds the built-in workflow from the same list. If a configured workflow reaches only some of these calls, the others keep using the built-in values without any error.
- **Status changes.** A task's status is set in three places: `TaskEntity.on_field_changed`, and twice in `SprintEntity.on_links_changed` by assigning `task.field_status`. Only the first moves the task's rows in its running sprints. On a scratch tracker, moving a task's row from `TODO` to `DONE` in one of two running sprints set the task to `DONE` and left its row under `TODO` in the other sprint. `validate_cards` reported nothing.
- **Sprint groups.** `SprintCard.section_structure` names `TODO`, `IN_PROGRESS`, and `DONE`, and `SprintCard` has one attribute per group. `SprintEntity` keeps three lists and repeats the three groups in `__init__`, `on_title_changed`, `on_links_changed`, `_find_task_link`, `move_task_to_status`, `change_state`, and `normalize`. Heading names are matched across the whole structure, and any other heading moves under `## Description`. On a scratch tracker, a `### REVIEW` group was written under `## Description`. Changing the structure dictionary therefore cannot keep a retired status group in a completed sprint, as task 19 requires.
- **Change handlers.** Every `on_field_changed` and `on_links_changed` starts with the same log call, then branches on the field name or on `section_path.partition("/")`. Task 19's status transition check and task 20's custom enum transition check are the same rule, but they would land in two separate chains of `if` statements.
- **Card checks.** Checks that need the whole card run in different places:
  - `UserEntity._validate_id` runs in the constructor and in `write()`.
  - The sprint schedule is checked only in `SprintEntity.write()`.
  - Links, assignees, comment IDs, and the epic tree are checked only in `validate_cards`.

  On a scratch tracker, `validate_cards` reported nothing for a committed sprint whose end time was not its start time plus its duration. Task 20 plans to run its required-field check from both `write()` and `validate_cards`.
- **Draft forms.** The `schedule_row` closure in `SprintEntity.__init__` replaces the date or period form in a changed row with its canonical value. Task 20 needs the same for custom `date` and `datetime` rows.
- **Change traversal.** `compare_card_items` already walks the differences between the committed and working cards and calls a `CardChangeObserver`. `LoggingCardChangeObserver` forwards each call to the entity.
### Visitor pattern

Do not add a visitor over sections, fields, or entities:

- Tasks 19 and 20 change data (values, defaults, transitions, and types), not the operations performed on a fixed set of classes.
- A visitor would add an accept method to every field class and entity, and would move each entity's rules away from the state they change.

The traversal that benefits from a visitor already exists: the change observer. [TASK-TTRACK-0025](TASK-TTRACK-0025.md) should classify actions in a second observer that runs alongside the entity observer, not inside the entities.
### Resulting structure

The diagram shows the classes after this task. Yellow blocks are the code this task adds or changes: `<<new>>` marks added code, and `<<changed>>` marks code whose members change. The other cards, sections, and links keep their current structure and are left out.

- **Configured rules.** Configuration reaches the rules through `ObjectStorage`. `FieldDefinition` checks both the task status and custom field values. Entities get their workflow only from `task_workflow(factory)` in `model/workflow.py`.
- **Status changes.** Every status change goes through `TaskEntity.change_status`, whether it comes from the task's row or from a sprint row moved between groups. The sprint's `### <status>` groups are named after the workflow values.
- **Change flow.** `compare_card_items` sends each change to the observers. The entity observer forwards it to the entity, which logs it once and dispatches it through its handler table.
- **Card checks.** `validate_cards` and every `write()` run the same `check()`.

```mermaid
classDiagram
    direction TB

    class Configuration {
        +task_workflow: FieldDefinition
        +schema(kind)
        +project_sprint_order(code)
    }
    class FieldDefinition {
        <<changed>>
        +values
        +default
        +transitions
        +check_value(value)
        +check_transition(old, new)
    }
    class workflow {
        <<module, new>>
        +task_workflow(factory)
    }
    class EntityFactory {
        <<abstract>>
        +configuration: Configuration
        +reference_time
        +get_object(id)
    }
    class ObjectStorage
    class Document {
        +body: Section tree
        +normalize()
        +write()
    }
    class Section {
        +text
        +sections
        +structure: child order
    }
    class create_sections {
        <<function, changed>>
        +HEADING_GROUPS marker
    }
    class TaskCard
    class SprintCard {
        <<changed>>
        +task_groups: status → InSprintTaskListSection
        +SprintCard(id, factory, statuses)
    }
    class FieldSection {
        +parsed_fields: Field list
        +set_fields(fields)
    }
    class InSprintTaskListSection {
        +parsed_tasks: InSprintTaskLink list
    }
    class Field {
        +field_name
        +field_value
    }
    class TaskStatusField {
        <<changed>>
        +status: TaskStatus
        +TaskStatusField(row, workflow)
    }
    class CustomFields {
        <<new>>
        +schema: name → FieldDefinition
        +rows()
        +apply_defaults()
        +check_required(section)
        +on_field_changed(old, new, has_history)
    }
    class EntityType {
        <<abstract, changed>>
        +field_handlers: field name → method
        +link_handlers: section path → method
        +on_field_changed(old, new, has_history)
        +on_links_changed(old, new, section_path)
        +check()
        +write()
    }
    class TaskEntity {
        <<changed>>
        +workflow: FieldDefinition
        +field_status: TaskStatusField
        +custom_fields: CustomFields
        +change_status(status)
    }
    class EpicEntity {
        <<changed>>
        +custom_fields: CustomFields
    }
    class ProjectEntity {
        <<changed>>
        +custom_fields: CustomFields
    }
    class SprintEntity {
        <<changed>>
        +workflow: FieldDefinition
        +groups: status → InSprintTaskLink list
    }
    class UserEntity
    class SprintListEntity
    class CardChangeObserver {
        <<interface>>
        +on_field_changed()
        +on_links_changed()
        +on_title_changed()
        +on_card_added()
    }
    class LoggingCardChangeObserver
    class ActionObserver {
        <<task 25>>
    }
    class compare_card_items {
        <<function>>
    }
    class validate_cards {
        <<function, changed>>
    }
    class resolve_changed_row {
        <<function, new>>
    }

    EntityFactory <|-- ObjectStorage
    ObjectStorage *-- Configuration : loads once per tracking root
    ObjectStorage ..> EntityType : creates and caches
    Configuration *-- FieldDefinition : workflow and custom field schemas
    EntityType --> EntityFactory : loads related cards
    EntityType *-- Document : card
    Document <|-- TaskCard
    Document <|-- SprintCard
    Document *-- Section : body
    Document ..> create_sections : builds the Section tree
    create_sections ..> Section : keeps written status headings
    TaskCard *-- FieldSection
    SprintCard *-- FieldSection
    SprintCard *-- InSprintTaskListSection : one per status group
    FieldSection *-- Field
    Field <|-- TaskStatusField
    TaskStatusField --> FieldDefinition : check_value
    EntityType <|-- TaskEntity
    EntityType <|-- EpicEntity
    EntityType <|-- ProjectEntity
    EntityType <|-- SprintEntity
    EntityType <|-- UserEntity
    EntityType <|-- SprintListEntity
    TaskEntity *-- CustomFields
    EpicEntity *-- CustomFields
    ProjectEntity *-- CustomFields
    TaskEntity --> FieldDefinition : workflow
    SprintEntity --> FieldDefinition : workflow
    TaskEntity ..> workflow : task_workflow
    SprintEntity ..> workflow : task_workflow
    workflow ..> FieldDefinition : BUILT_IN_WORKFLOW
    SprintEntity --> TaskEntity : change_status for a moved row
    TaskEntity --> SprintEntity : move_task_to_status in running sprints
    CustomFields --> FieldDefinition : check_value and check_transition
    CustomFields --> FieldSection : rows the entity does not model
    CustomFields ..> resolve_changed_row : date rows
    SprintEntity ..> resolve_changed_row : schedule rows
    compare_card_items --> CardChangeObserver : field, link, title, and card-added changes
    CardChangeObserver <|.. LoggingCardChangeObserver
    CardChangeObserver <|.. ActionObserver
    LoggingCardChangeObserver --> EntityType : forwards each change
    validate_cards --> EntityType : check() on every card

    style workflow fill:#fff176,stroke:#b59f00
    style FieldDefinition fill:#fff176,stroke:#b59f00
    style SprintCard fill:#fff176,stroke:#b59f00
    style create_sections fill:#fff176,stroke:#b59f00
    style TaskStatusField fill:#fff176,stroke:#b59f00
    style CustomFields fill:#fff176,stroke:#b59f00
    style EntityType fill:#fff176,stroke:#b59f00
    style TaskEntity fill:#fff176,stroke:#b59f00
    style EpicEntity fill:#fff176,stroke:#b59f00
    style ProjectEntity fill:#fff176,stroke:#b59f00
    style SprintEntity fill:#fff176,stroke:#b59f00
    style validate_cards fill:#fff176,stroke:#b59f00
    style resolve_changed_row fill:#fff176,stroke:#b59f00
```
### Implementation

1. **Status rules.**
   - Use the `FieldDefinition` from [TASK-TTRACK-0018](TASK-TTRACK-0018.md) as the single rule object for a typed value. Give it two methods:
     - `check_value(value)` raises `ValueError` for a value of the wrong type or outside the enum values.
     - `check_transition(old, new)` raises `ValueError` naming both values. An unchanged value passes.
     - Callers report either error at the row through `Field._parse_value`.
   - Make `TaskStatus` and `TaskStatusField` take the definition as a required argument instead of `allowed_values`. Read the creation default from it instead of `"TODO"`.
   - Rename `configuration._BUILT_IN_TASK_STATUS` to `BUILT_IN_WORKFLOW`, writing out its values `TODO`, `IN_PROGRESS`, and `DONE`. Add `model/workflow.py` with `task_workflow(factory)`, which returns it.
   - Give `TaskEntity` and `SprintEntity` a `workflow` attribute set from `task_workflow(self.factory)`, and pass it to every status they build.
   - Delete `_TASK_STATUS_VALUES`.
2. **Status changes.** Add `TaskEntity.change_status(status)`:
   - It checks `workflow.check_transition(old, new)` from the current status. A new card passes.
   - It sets `field_status` and calls `move_task_to_status` for each running sprint in `active_sprints`. The sprint whose row moved already has the row in the new group and leaves it.
   - Call it from the status branch of `on_field_changed` and in place of the two `task.field_status = ...` assignments in `SprintEntity.on_links_changed`.
3. **Custom fields.** Add `CustomFields` in `model/custom_fields.py`. It is built from the `## Fields` rows that the entity does not model and from a schema mapping field names to `FieldDefinition`.
   - It provides `rows()` for `set_fields`, `apply_defaults()`, `check_required(section)`, and `on_field_changed(old, new, has_history)`.
   - `TaskEntity`, `EpicEntity`, and `ProjectEntity` build it with an empty schema and write `set_fields([*modeled, *custom.rows()])`.
   - Users and sprints keep their extra rows as they do now.
4. **Draft forms.** Move `schedule_row` to `date_forms.py` as `resolve_changed_row(field, resolve)`. Use it for the sprint schedule rows, and from `CustomFields` for `date` and `datetime` definitions.
5. **Card checks.** Add `EntityType.check()` for checks that need the whole card.
   - Call it from each `write()` before rendering, and from `validate_cards` for every card.
   - Move into it the consistency checks from `SprintEntity._normalize_schedule`; `normalize()` still derives the missing schedule value.
   - Move `UserEntity._validate_id` into it.
   - Call `CustomFields.check_required` from the task, epic, and project `check()`.
   - In `SprintEntity.check()`, report a running sprint's row that sits under a group other than its task's status, at the row.
6. **Change handlers.** Move the shared log call into `EntityType.on_field_changed` and `on_links_changed`. Then dispatch through a class-level table that maps a field name or section path to a method, such as `{"Depends on": _sync_linked_tasks, "Epics": _sync_epics}` in `TaskEntity`.
   - A key ending in `/*` matches every heading under that section, as for `Sprints/*` and `Tasks/*`.
   - Field names without an entry go to `CustomFields.on_field_changed`.
7. **Sprint groups.**
   - **Structure marker.** Add a marker beside `TEXT_WITH_HEADINGS`, such as `HEADING_GROUPS`, for a section whose child headings come from the card text rather than the structure. `extract_unknown_sections` and `create_sections` keep every direct child heading of such a section as a child section in written order, then append the missing names that the caller passes.
   - **Sprint card.** Build `SprintCard`'s structure per instance, with `## Tasks` as a `HEADING_GROUPS` section named after the workflow values. Expose the groups as `task_groups: dict[str, InSprintTaskListSection]`.
   - **Sprint entity.** Replace `todo_tasks`, `in_progress_tasks`, and `done_tasks` with `groups: dict[str, list[InSprintTaskLink]]` in the `SprintEntity` methods listed in the findings. `normalize()` writes the groups in dictionary order.
   - **Unknown groups.** `SprintEntity.check()` reports a group heading that is not a workflow value in an open or running sprint. A completed sprint keeps it.
### Tests

- The existing suite passes without changes to its expected card text. A second `ttrack.py --compare` leaves the live tracker unchanged.
- A sprint card with `### REVIEW` under `## Tasks` keeps the heading under `## Tasks` when the sprint is completed. When it is open or running, the heading is reported at its line.
- `validate_cards` reports a committed sprint whose end time is not its start time plus its duration, at `## Fields`.
- A task is in two running sprints. Moving its row from `TODO` to `DONE` in one sprint also moves its row in the other. If that other row was edited into a third group, the edit is reported as a conflict.
- `validate_cards` reports a running sprint's row under a group other than its task's status.
- A transition that a `FieldDefinition` rejects is reported at the row with the old and new values. An unchanged value passes.
### Delivery

Card behavior stays the same for the built-in workflow and for trackers without custom fields. There is one fix: moving a task's row in one running sprint now also moves it in the task's other running sprints. `check_task_tracking.py` and the pre-commit hook now also report:
- an inconsistent sprint schedule;
- an unknown status group in an open or running sprint;
- a running sprint's row that disagrees with its task's status.

Task 19 then returns the configured workflow from `task_workflow` and adds the project group order. Task 20 passes in the configured schemas and implements the type checks in `FieldDefinition.check_value`.
### Notes

- **Task 19 after this task:** it reads the configured workflow in `task_workflow` and orders the sprint groups. The groups dictionary, the transition check, and the unknown-group report come from this task.
- **Workflow actions:** if a configured workflow later sets fields or requires values on a transition, add a `WorkflowObserver` beside `LoggingCardChangeObserver`, as [TASK-TTRACK-0025](TASK-TTRACK-0025.md) does for actions. The entities keep the reciprocal links.
- **Task 20 after this task:** it implements steps 1 to 5 in `CustomFields` and `FieldDefinition`.
- **Heading names:** sprint card headings are matched by name across the whole card, so a status named like another sprint card heading, such as `Description`, would be read as that heading. TASK-TTRACK-0018 should reject such workflow values.
## Epics
- [EPIC-TTRACK-0006](../all_epics/EPIC-TTRACK-0006.md)
## Depends on
- is blocked by [TASK-TTRACK-0018](TASK-TTRACK-0018.md) Load the tracker configuration in the v2 model and remove the v1 reader
- blocks [TASK-TTRACK-0019](TASK-TTRACK-0019.md) Order sprint status groups by project and sprint state
- blocks [TASK-TTRACK-0028](TASK-TTRACK-0028.md) Require the task workflow in the tracker configuration
- blocks [TASK-TTRACK-0020](TASK-TTRACK-0020.md) Check custom fields and write their creation defaults
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
