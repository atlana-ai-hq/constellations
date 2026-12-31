# Template — `tech-spec/boundaries.md`

Defines the edges of the system. Draft and confirm this section first.

```markdown
# Boundaries

**Status:** draft | agreed | N/A — <reason>
**Serves:** US-1 … US-n

## Inside the system
- <component / responsibility we own and build>

## Outside the system
| Dependency | What we use it for | Owner | Failure impact |
| --- | --- | --- | --- |
| <Stripe / OS keychain / S3 / user's shell> | <purpose> | <third party / user / other team> | <what breaks if it is down> |

## Interfaces at the edge
- <who or what talks to us, and how: browser, CLI, webhook, cron, another service>

## Assumptions
- <what we assume about the environment, scale, users> (assumption)

## Technical non-goals
- <what we deliberately will not handle: multi-region, offline mode, Windows support>

## Open questions
- <question> — assumption taken: <…>
```

Checks:
- Every PRD non-goal that has a technical side appears under **Technical non-goals**.
- Each external dependency has a failure impact; those feed `errors-edge-cases.md`.
