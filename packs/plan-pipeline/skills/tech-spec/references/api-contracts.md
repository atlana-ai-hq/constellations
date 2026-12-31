# Template — `tech-spec/api-contracts.md`

Every interface a caller depends on: HTTP endpoints, CLI commands, events, and public module interfaces between components.

````markdown
# API contracts & interfaces

**Status:** draft | agreed | N/A — <reason>
**Serves:** US-1 … US-n
**Conventions:** <JSON, snake_case, ISO-8601 UTC timestamps, cursor pagination, versioning `/v1`>

## Endpoints
### `POST /v1/projects`
- **Serves:** US-2  ·  **Auth:** signed-in user  ·  **Permission:** `project:create`
- **Request**
  ```json
  { "name": "string, 1–80 chars" }
  ```
- **Responses**
  | Status | When | Body |
  | --- | --- | --- |
  | 201 | created | `{ "id": "uuid", "name": "string" }` |
  | 422 | invalid name | `{ "error": { "code": "validation_failed", "fields": { "name": ["…"] } } }` |
  | 401 | not signed in | `{ "error": { "code": "unauthenticated" } }` |
- **Idempotency / rate limit:** <if any>

## CLI commands (if applicable)
### `tool sync --direction <push|pull>`
- **Exit codes:** 0 ok · 1 usage · 2 conflict
- **Output:** <human text; `--json` shape>

## Events / messages (if applicable)
### `project.created`
- **Producer:** <component> · **Consumers:** <components>
- **Payload:** `{ "id": "uuid", "owner_id": "uuid", "at": "timestamp" }`

## Internal interfaces
### `Projects.create(owner, attrs) :: {:ok, Project} | {:error, Changeset}`
- **Called by:** <component> · **Guarantees:** <invariants>

## Compatibility
- <how contracts change: additive only, deprecation window, version bump rules>

## Open questions
- …
````

Checks:
- Every error code used here is defined in `errors-edge-cases.md`.
- Every endpoint names its permission, defined in `security.md`.
