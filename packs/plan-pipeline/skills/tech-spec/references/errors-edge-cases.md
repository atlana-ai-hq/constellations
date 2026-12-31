# Template — `tech-spec/errors-edge-cases.md`

How the system fails, and the unusual inputs it must survive.

```markdown
# Error handling & edge cases

**Status:** draft | agreed | N/A — <reason>
**Serves:** US-1 … US-n

## Principles
- <errors are explicit values, never silent; user sees a next step; logs carry a request id; no stack traces to clients>

## Error catalog
| Code | Meaning | HTTP / exit | User sees | Logged as | Retry? |
| --- | --- | --- | --- | --- | --- |
| validation_failed | input rejected | 422 | field messages | info | no |
| unauthenticated | no session | 401 | sign-in prompt | info | no |
| upstream_unavailable | <dependency> down | 503 | "try again shortly" | error | yes, backoff 3× |

## Dependency failures
| Dependency | Failure | Behaviour |
| --- | --- | --- |
| <from boundaries.md> | timeout / 5xx / bad data | <degrade, queue, fail fast> |

## Edge cases by story
### US-1: <title>
- <empty input / duplicate submit / concurrent edit / max length / unicode / timezone / offline> → <expected behaviour>

### US-2: …

## Open questions
- …
```

Checks:
- Every edge case here is a candidate test; idea-planner turns them into test-task acceptance criteria.
- Every dependency in `boundaries.md` appears under **Dependency failures**.
