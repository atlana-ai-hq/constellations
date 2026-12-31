# Template — `tech-spec/system-design.md`

How the inside of the system is organised.

````markdown
# System design

**Status:** draft | agreed | N/A — <reason>
**Serves:** US-1 … US-n

## Stack
| Layer | Choice | Why |
| --- | --- | --- |
| <runtime / framework / storage / hosting> | <choice> | <reason; link Decision Dn> |

## Components
| Component | Responsibility | Talks to | Serves |
| --- | --- | --- | --- |
| <name> | <one responsibility> | <components / externals> | US-1, US-2 |

## Diagram
```mermaid
flowchart LR
  user[User] --> ui[Web UI]
  ui --> api[API]
  api --> db[(Postgres)]
```

## Key flows
### Flow: <story US-1 happy path>
1. <actor> does <action>
2. <component> <does what> → <component>
3. …

## Cross-cutting
- **Configuration:** <env vars, config files>
- **Logging / observability:** <what is logged, where>
- **Performance targets:** <only if they differ from "feels instant">

## Open questions
- …
````

Checks:
- One responsibility per component; if a component description needs "and", consider splitting.
- Every MVP story has at least one key flow or is covered by one.
