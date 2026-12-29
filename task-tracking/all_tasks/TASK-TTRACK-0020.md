# Check custom fields and write their creation defaults

## Fields

| Name | Value |
| --- | --- |
| FIELD_ID | TASK-TTRACK-0020 |
| FIELD_ASSIGNEE | |
| FIELD_STATUS | DONE |

## Description

Apply the custom field schemas that [TASK-TTRACK-0018](TASK-TTRACK-0018.md) loads to project, epic, and task cards. Today a card keeps any extra field row as written, unchecked.

### Implementation

1. Check every field row that the entity does not model against the schema for its kind in `factory.configuration`, in the `TaskEntity`, `EpicEntity`, and `ProjectEntity` constructors. Raise `ParseError` at the row for an unknown field and for a value that does not match its type: strict decimal `integer`, literal `true` or `false`, `date`, `datetime`, or an `enum` value.
2. Add `on_created()` to these entities and call it from `compare_card_items` for a card without history, through the observer. Write each absent field that declares a `default`.
3. Add `check_required_fields()` and call it from each entity's `write()` and from `validate_cards`, so a required field without a value is reported at `## Fields`. A schema change that adds a required field then fails until every live card has a value.
4. Accept the [date forms](../../docs/technical-specification.md#dates-and-periods) in a changed `date` or `datetime` custom row with `resolve_date`, as the sprint schedule rows do.
5. Check a changed custom `enum` value against its `transitions` in `on_field_changed` for a committed card, naming the entity, the field, and the old and new value.
6. Describe custom field checks, defaults, and date forms in the format guide.
### Tests

- Each type accepts a valid value and reports an invalid one at its row. An unknown field is reported.
- A new task gets the declared default for an absent field. A committed task does not.
- After the schema adds a required field, `validate_cards` reports each live card without it.
- A disallowed custom enum transition is reported with its old and new values.
- `{FIELD_DUE}:{tomorrow}` in a changed `date` row is written as the resolved date.
### Notes

- New cards get their defaults in `EntityType.on_card_added`, not a separate `on_created()`.
- `CustomFields` ignores schema entries the entity models, such as the task's `FIELD_STATUS`, and checks values when the card is read; `on_field_changed` checks only transitions.
- Custom field schema changes are not migrated.
## Epics
- [EPIC-TTRACK-0006](../all_epics/EPIC-TTRACK-0006.md)
## Depends on
- is blocked by [TASK-TTRACK-0018](TASK-TTRACK-0018.md) Load the tracker configuration in the v2 model and remove the v1 reader
- is blocked by [TASK-TTRACK-0027](TASK-TTRACK-0027.md) Reorganize field rules, sprint groups, and card checks for configured values
## Sprints
### Active
### Completed
### Backlog
## Comments
<!-- ### COMMENT -->
