# Template — `tech-spec/security.md`

Who can do what, and how data and secrets stay safe.

```markdown
# Security & permissions

**Status:** draft | agreed | N/A — <reason>
**Serves:** US-1 … US-n

## Authentication
- <method: session cookie, OAuth provider, API token, none (local tool)>
- <session lifetime, logout, password / token rules>

## Roles
| Role | Who | Serves |
| --- | --- | --- |
| owner | creator of a project | US-2 |
| member | invited user | US-3 |

## Permissions matrix
| Permission | owner | member | anonymous |
| --- | --- | --- | --- |
| project:create | ✅ | ✅ | ❌ |
| project:delete | ✅ | ❌ | ❌ |

**Enforced at:** <one place — context/policy module, middleware> · **Default:** deny.

## Data protection
- **Personal data:** <fields from data-model.md>; encrypted at rest: <yes/no/how>
- **In transit:** <TLS everywhere>
- **Multi-tenant isolation:** <every query scoped by owner/org id>

## Secrets
- <where secrets live (env, vault), never in repo or client, rotation>

## Threats & mitigations
| Threat | Mitigation |
| --- | --- |
| IDOR on `/projects/:id` | scope lookups by current user; test it |
| injection | parameterised queries only |
| brute-force login | rate limit + lockout |

## Open questions
- …
```

Checks:
- Every endpoint permission in `api-contracts.md` appears in the matrix.
- Each threat mitigation that is code becomes a test in the plan.
