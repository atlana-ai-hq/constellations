---
name: tech-spec
description: >-
  Writes the technical specification for an agreed PRD and story map as an
  index plus one section per topic. Boundaries, system design, data model and
  schema, API contracts and interfaces, error handling and edge cases, security
  and permissions, and CI/CD pipelines. Use when the user asks for a tech spec,
  technical design, architecture, data model, schema, API contract, or "how will
  we build it". Step 3 of the plan pipeline. Do not use for the PRD
  (generate-prd), user stories (story-map), the work breakdown (idea-planner),
  or writing files to the plan folder (write-development-plan).
---

# Tech spec

Step **3** of the plan pipeline:

```
generate-prd → story-map → tech-spec → idea-planner → write-development-plan → start-*
```

The tech spec defines **how** the MVP stories get built, and the contracts every issue will build against. It is split into **one section per topic** so each stays reviewable and each plan issue can link to exactly the section it implements.

Input: the agreed **PRD** and **story map** (chat or plan folder). If the story map is missing, offer **story-map** first. Scope the spec to the stories in the release being planned (normally **MVP**); do not design for **Later** stories beyond leaving room.

Present it section by section as an **HTML preview page** (see *Preview gate*) with a short summary in the conversation. Do not write plan files — **write-development-plan** saves them as `tech-spec/README.md` + one file per section.

## Sections

| # | File | Covers | Template |
|---|------|--------|----------|
| 1 | `boundaries.md` | What is inside the system, what is outside, external dependencies, assumptions, explicit technical non-goals | [references/boundaries.md](references/boundaries.md) |
| 2 | `system-design.md` | Components, responsibilities, runtime/stack choices, key flows, diagram | [references/system-design.md](references/system-design.md) |
| 3 | `data-model.md` | Entities, relationships, schema (tables/columns/types/constraints/indexes), migrations, retention | [references/data-model.md](references/data-model.md) |
| 4 | `api-contracts.md` | Endpoints / commands / events / module interfaces, request and response shapes, versioning | [references/api-contracts.md](references/api-contracts.md) |
| 5 | `errors-edge-cases.md` | Error taxonomy, how each surfaces to user and logs, retries, edge cases per story | [references/errors-edge-cases.md](references/errors-edge-cases.md) |
| 6 | `security.md` | Authentication, authorization and permissions matrix, data protection, secrets, threats | [references/security.md](references/security.md) |
| 7 | `ci-cd.md` | Pipeline stages, quality gates, environments, deploy and rollback, branch rules | [references/ci-cd.md](references/ci-cd.md) |

Read the matching reference template before drafting each section.

The index (`tech-spec/README.md`) lists the sections with a one-line summary and status each:

```markdown
# Tech spec: <Product>

**PRD:** [../prd.md](../prd.md)  ·  **Story map:** [../story-map.md](../story-map.md)  ·  **Scope:** MVP (US-1 … US-6)

| Section | Summary | Status |
| --- | --- | --- |
| [Boundaries](boundaries.md) | <one line> | agreed |
| [System design](system-design.md) | <one line> | agreed |
| [Data model](data-model.md) | <one line> | agreed |
| [API contracts](api-contracts.md) | <one line> | agreed |
| [Errors & edge cases](errors-edge-cases.md) | <one line> | agreed |
| [Security & permissions](security.md) | <one line> | agreed |
| [CI/CD](ci-cd.md) | <one line> | N/A — <reason> |

## Decisions
- D1: <decision> — <why> — <alternatives rejected>
```

## Process

1. Read PRD and story map. List the in-scope stories and their acceptance criteria.
2. Draft **Boundaries** first and confirm it — every other section depends on it.
3. Then System design → Data model → API contracts (each builds on the previous).
4. Then Errors & edge cases, Security, CI/CD.
5. Check in after each section or pair of sections. Do not dump all seven at once.
6. Record significant choices in **Decisions** (D1, D2, …) with the rejected alternative.
7. Only after **all seven** sections are `agreed` or `N/A — <reason>` and the user fully
   approves the tech-spec step, offer **idea-planner** ("break the MVP stories into
   streams, milestones, issues, tasks"). Partial continue stays inside tech-spec.

## Preview gate (HTML)

When you have a draft, follow the **plan-preview** skill: write it as `tech-spec` JSON
([schema](../plan-preview/references/schemas.md), [example](../plan-preview/references/examples/tech-spec.json)) and run
`python3 "<skills>/plan-preview/scripts/plan_preview.py" render tech-spec <file.json> --project "<Name>"`,
where `<skills>` is the absolute path of the folder that holds this skill's folder: the project's `.claude/skills`, or `~/.claude/skills`.
Reply with a short summary and the `file://` link, then **stop and wait**. You may render after each section or pair of sections (status `draft`) so the user can follow along; the step is approved only once all seven sections are reviewed.

User replies on the preview:

- **`plan-preview: CONTINUE tech-spec …`** (or "approve so far"): stay in this skill. Apply
  notes, set the reviewed sections to `agreed` (or `N/A — <reason>`), draft the remaining
  sections named in the message (typically `api-contracts`, `errors-edge-cases`,
  `security`, `ci-cd`), re-render, and wait again. **Do not** run `approve tech-spec`.
  **Do not** start idea-planner.
- **`plan-preview: APPROVE tech-spec …`**: only valid when every section is `agreed` or
  `N/A — <reason>`. Run `… approve tech-spec --project "<Name>"` and offer **idea-planner**.
  The CLI exits 2 if any section is still unfinished.
- **`plan-preview: CHANGES …`**: revise, re-render the same step, and wait again.

Put each section's full markdown in `content` (tables, mermaid diagrams for system design, permissions matrix for security).

## Rules

- **Every section exists.** If a topic does not apply (CLI tool with no API, no CI yet), write `Status: N/A — <reason>` in one line. Never silently omit.
- **Lean for small projects.** A section can be five lines. Depth follows risk, not ceremony.
- **Trace to stories.** Each entity, endpoint, error, and permission names the story IDs it serves (`Serves: US-1, US-3`). Anything serving no story is out of scope — remove it or ask.
- **Contracts are concrete.** Field names, types, status codes, error codes. "Returns the user" is not a contract.
- **Respect the repo.** If code already exists, read it and describe the current state before proposing changes. Do not redesign what works.
- **No work breakdown here.** No milestones, issues, or tasks — that is **idea-planner**.
- **Open questions are explicit** at the end of each section, with the assumption taken.
