# v2 file templates

`<P>` is the plan folder (`.plan/` or `../<repo>-plan/`). Paths below are relative to `<P>`.

## `plan.yml`

```yaml
version: 2
location: in-project   # in-project | sibling
project: <repo>
release: MVP
```

## `README.md` (plan index)

```markdown
# [Plan title]

## Goal
[One line: what and why]

**Location:** in-project | sibling (`../<repo>-plan/`)  ·  **Release planned:** MVP

## Documents
| Step | File | Status |
| --- | --- | --- |
| PRD | [prd.md](prd.md) | agreed \| missing |
| Story map | [story-map.md](story-map.md) | agreed \| missing |
| Tech spec | [tech-spec/](tech-spec/) | agreed \| partial \| missing |
| Work plan | [stories/](stories/) | US-1 … US-n |

## Stories
| Story | Title | Release | Git branch | Depends on | Status |
| --- | --- | --- | --- | --- | --- |
| [US-1](stories/US-1/) | [Title] | MVP | `story/us-1-[slug]` | None | not started |

## Story order
1. [US-1](stories/US-1/) — [why first]
2. [US-2](stories/US-2/) — BLOCKED BY US-1

## Parallelizable work
- US-2 and US-3: [why independent]
- US-1 streams 1 and 2: [why]

## Git model
- `main` ← `story/us-<S>-<slug>` ← `stream/us-<S>-s<T>-<slug>`
- A story merges to `main` only when every stream is merged into it and its merge gate passes.
```

## `prd.md`, `story-map.md`

Write the agreed **generate-prd** and **story-map** output verbatim (they are already in final markdown form). Fix relative links only.

## `tech-spec/`

`tech-spec/README.md` is the index from **tech-spec**; each section is its own file:
`boundaries.md`, `system-design.md`, `data-model.md`, `api-contracts.md`, `errors-edge-cases.md`, `security.md`, `ci-cd.md`. A section marked N/A is still written (one line with the reason).

## `stories/US-<S>/README.md`

```markdown
# US-<S>: [Title]

**Release:** MVP  ·  **Activity:** A<n> [Activity]  ·  **PRD feature:** F<n>
**Git branch:** `story/us-<S>-[slug]` (from `main`)
**Depends on:** None | [US-n](../US-n/)

**As a** [persona], **I want** [action], **so that** [outcome].

## Merge gate
Merge `story/us-<S>-[slug]` into `main` only when every stream below is merged into it and all of these pass:
- [ ] Given …, when …, then …
- [ ] Given …, when …, then …

## Spec
- [Data model](../../tech-spec/data-model.md)
- [API contracts](../../tech-spec/api-contracts.md)

## Streams
| Stream | Git branch | Parallel with |
| --- | --- | --- |
| [1 — Name](streams/1/) | `stream/us-<S>-s1-[slug]` | None \| Stream 2 |
```

## `stories/US-<S>/streams/<T>/README.md`

```markdown
# US-<S> · Stream <T>: [Name]

**Story:** [US-<S> — Title](../../README.md)
**Purpose:** [What this stream delivers]
**Git branch:** `stream/us-<S>-s<T>-[slug]` (from `story/us-<S>-[slug]`, merges back into it)
**Depends on:** None | [Stream X](../X/) | [Milestone X.Y](../X/milestones/Y/)
**Parallel with:** None | [Stream Y](../Y/)

## Milestones
- [Milestone <T>.1 — Title](milestones/1/)
- [Milestone <T>.2 — Title](milestones/2/)
```

## `stories/US-<S>/streams/<T>/milestones/<N>/README.md`

```markdown
# US-<S> · Milestone <T>.<N>: [Name]

**Story:** [US-<S> — Title](../../../../README.md)
**Stream:** [<T> — Name](../../README.md)
**Goal:** [What this milestone achieves]
**Depends on:** None | [Milestone <T>.<N-1>](../<N-1>/)

## Issues
- [<T>.<N>.1 Title](<N>.1.md)
- [<T>.<N>.2 Title](<N>.2.md)
```

## `stories/US-<S>/streams/<T>/milestones/<N>/<N>.<M>.md`

```markdown
# US-<S> · Issue <T>.<N>.<M>: [Title]

**Story:** [US-<S> — Title](../../../../README.md)
**Stream:** [<T> — Name](../../README.md)
**Milestone:** [<T>.<N> — Name](README.md)
**Spec:** [API contracts § POST /v1/x](../../../../../../tech-spec/api-contracts.md) | none
**Description:** [What needs to be done]
**Tests:** required | not applicable — [reason]

## Tasks
- [ ] Task <T>.<N>.<M>.1: [Specific action]
  **Acceptance criteria:**
  - [Observable done-condition]
  - [Observable done-condition]
- [ ] Task <T>.<N>.<M>.2: Write tests for [behavior]
  **Acceptance criteria:**
  - Covers [happy path]
  - Covers [edge / failure]
  - [Project test command] passes

## Dependencies
- Task <T>.<N>.<M>.2 → BLOCKED BY Task <T>.<N>.<M>.1
- Task … → RELATED TO …
- Task … → NEXT after …

## Blocks
- <T>.<N>.<M>.1 blocks: [<T>.<N>.<M+1>](<N>.<M+1>.md)
```

Omit **Blocks** when nothing is blocked by this issue.

## Relative link cheat sheet (from an issue file)

| Target | Link |
| --- | --- |
| Milestone README | `README.md` |
| Stream README | `../../README.md` |
| Story README | `../../../../README.md` |
| Another story's issue | `../../../../../US-2/streams/1/milestones/1/1.1.md` |
| Tech spec section | `../../../../../../tech-spec/<file>.md` |
| PRD | `../../../../../../prd.md` |
