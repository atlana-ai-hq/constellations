# Template — `tech-spec/data-model.md`

Entities, relationships, and the concrete schema.

````markdown
# Data model

**Status:** draft | agreed | N/A — <reason>
**Serves:** US-1 … US-n

## Entities
| Entity | Meaning | Owner component | Serves |
| --- | --- | --- | --- |
| User | <what it represents> | <component> | US-1 |

## Relationships
```mermaid
erDiagram
  USER ||--o{ PROJECT : owns
  PROJECT ||--o{ TASK : contains
```

## Schema
### `users`
| Column | Type | Null | Default | Constraint / index |
| --- | --- | --- | --- | --- |
| id | uuid | no | gen_random_uuid() | PK |
| email | citext | no | | UNIQUE |
| inserted_at | timestamptz | no | now() | |

### `<table>`
…

(For non-SQL storage, describe the document/key shape and the file format instead.)

## Invariants
- <rule the data must always satisfy: "a task always belongs to exactly one project">

## Migrations
- <ordered list of migrations, and whether they are reversible>

## Retention & privacy
- <what is personal data, how long it is kept, how it is deleted>

## Open questions
- …
````

Checks:
- Every invariant is enforced somewhere (constraint, validation, or both) — say where.
- Personal data fields are marked and referenced from `security.md`.
