---
name: idea-planner
description: >-
  Breaks agreed user stories into streams, milestones, issues, and tasks (with
  tests and acceptance criteria), maps dependencies, and presents the plan in
  the conversation. Each user story becomes its own integration git branch and
  its streams are parallel sub-branches. Use when planning a project,
  structuring work, organizing tasks, creating roadmaps, or sequencing work.
  Step 4 of the plan pipeline. Do not use for the PRD (generate-prd), the story
  map (story-map), the tech spec (tech-spec), or writing the plan to disk
  (write-development-plan).
---

# Idea Planner

Step **4** of the plan pipeline:

```
generate-prd → story-map → tech-spec → idea-planner → write-development-plan → start-*
```

Hierarchy (required):

```
User Story → Streams → Milestones → Issues → Tasks
```

- **User story** — one vertical slice from the story map (`US-1`). Becomes one **integration git branch** (`story/us-1-<slug>`). It merges to `main` only when **all** its streams are done and its acceptance criteria pass.
- **Stream** — a parallel line of work *inside* a story (e.g. API vs UI). Becomes a git branch off the story branch (`stream/us-1-s1-<slug>`) and merges back into the story branch. One stream is normal for a small story.
- **Milestone** — a demonstrable phase inside a stream.
- **Issue** — a deliverable unit inside a milestone.
- **Task** — one-session work item. Every task has **Acceptance criteria**. Issues that change code always include at least one **test** task.

Present the plan as an **HTML preview page** (see *Preview gate*) with a short summary in the conversation. Do not create plan files here; **write-development-plan** does that.

When the plan is approved, hand off to **write-development-plan**; its last step suggests a private repo named `<project_name>-plan` for the plan.

When the user asks to start work from the saved plan: a whole story → **start-story**; one stream → **start-stream**; one milestone → **start-milestone**; "what's next" → **start-plan**.

## Inputs

1. **Story map** (chat or `story-map.md`) — which stories, in which order, with their acceptance criteria. Plan the release the user picks (default **MVP**).
2. **Tech spec** (chat or `tech-spec/`) — contracts the issues build against. Link issues to the sections they implement.
3. **PRD** — non-goals; never plan work for a non-goal.

If there is no story map, offer **story-map** (and **generate-prd**) first. For a tiny project the user may skip them: then derive one story `US-1` from the goal, write its acceptance criteria with the user, and say so in the plan.

Do not re-plan stories that are already in the plan folder and done; add new stories with the next free IDs.

## Process

For each story in scope, in story-map order:

1. **Restate** the story and its acceptance criteria (these become the story's merge gate).
2. **Slice streams** only where work can genuinely run in parallel (see Stream guidelines). Default: one stream.
3. **Assign milestones** to each stream.
4. **Break** milestones into issues; link each issue to the tech-spec sections it implements.
5. **Define** tasks (atomic, actionable).
6. **Guarantee tests** — every code-producing issue gets a test task. Use the story's acceptance criteria and the tech spec's edge cases as test criteria.
7. **Write acceptance criteria** on every task.
8. **Map** dependencies inside the story, and between stories (`US-2 → BLOCKED BY US-1`).
9. **Close the story**: the last milestone of the story must make every story acceptance criterion demonstrably pass.

## Output format

```markdown
# [Project Name]

## Goal
[One line]

## Stories in scope
| Story | Title | Release | Streams | Depends on | Git branch |
| --- | --- | --- | --- | --- | --- |
| US-1 | [Title] | MVP | 2 | None | `story/us-1-signup` |
| US-2 | [Title] | MVP | 1 | US-1 | `story/us-2-create-project` |

---

## US-1: [Title]
**As a** [persona], **I want** [action], **so that** [outcome].
**Merge gate (story acceptance criteria):**
- Given …, when …, then …
- …
**Spec:** [data-model](tech-spec/data-model.md), [api-contracts](tech-spec/api-contracts.md)
**Depends on:** None | US-n

### Stream 1: [Name]
**Purpose:** [What this stream delivers]
**Git branch:** `stream/us-1-s1-[slug]`
**Parallel with:** [None | Stream 2 — after Issue x.x.x | fully parallel]

#### Milestone 1.1: [Name]
**Goal:** [Demonstrable result]
**Depends on:** [None | Milestone 2.1]

##### Issue 1.1.1: [Title]
**Description:** [What needs to be done]
**Spec:** [api-contracts § POST /v1/projects](tech-spec/api-contracts.md)
**Tests:** required | not applicable — [reason]

- [ ] Task 1.1.1.1: [Specific action]
  **Acceptance criteria:**
  - [Observable condition]
  - [Observable condition]
- [ ] Task 1.1.1.2: Write tests for [behavior]
  **Acceptance criteria:**
  - Covers [happy path]
  - Covers [edge case from errors-edge-cases.md]
  - [Project test command] passes

**Dependencies:**
- Task 1.1.1.2 → NEXT after Task 1.1.1.1

### Stream 2: [Name]
…

### US-1 dependency summary
- Streams 1 and 2 can start together: [yes/no — why]
- Execution order: 1.1.1.1 → 1.1.1.2 → 2.1.1.1 …
- Blocking tasks: 1.1.1.1 blocks 2.1.1.1
- Story closes when: all streams merged into `story/us-1-…` and merge gate passes

---

## US-2: [Title]
…

## Cross-story summary
- Story order: US-1 → US-2 (BLOCKED BY US-1) → US-3 (parallel with US-2)
- Stories that can run in parallel: [US-2 and US-3 — independent data and UI]
```

## Preview gate (HTML)

When you have a draft, follow the **plan-preview** skill: write it as `plan` JSON
([schema](../plan-preview/references/schemas.md), [example](../plan-preview/references/examples/plan.json)) and run
`python3 "<skills>/plan-preview/scripts/plan_preview.py" render plan <file.json> --project "<Name>"`,
where `<skills>` is the absolute path of the folder that holds this skill's folder: the project's `.claude/skills`, or `~/.claude/skills`.
Reply with a short summary and the `file://` link, then **stop and wait**. The page shows stats, a tab per story, parallel stream lanes, and a warning for every code issue without a test task. Fix those warnings or explain them.
Only after the user approves, run `… approve plan --project "<Name>"` and offer **write-development-plan**.
If they ask for changes (or paste `plan-preview: CHANGES …`), revise, re-render the same step, and wait again.


## IDs

IDs are **local to their story**; always qualify them with the story when ambiguous: `US-1 · 1.2.1`.

| Level | Pattern | Example |
|-------|---------|---------|
| Story | `US-<S>` | `US-3` |
| Stream | `<T>` | `1`, `2` |
| Milestone | `<T>.<N>` | `1.2` |
| Issue | `<T>.<N>.<M>` | `1.2.1` |
| Task | `<T>.<N>.<M>.<K>` | `1.2.1.3` |

Unpadded numbers. Story IDs come from the story map and never change.

## Git naming

- Story: `story/us-<S>-<slug>` from `main`.
- Stream: `stream/us-<S>-s<T>-<slug>` from the story branch.
- Slugs: kebab-case, ≤ 4 words.

## Story guidelines

- A story must be a **vertical slice** that fits ~1–2 weeks. If the breakdown exceeds ~4 milestones total, tell the user and suggest splitting the story in the story map instead of planning a giant branch.
- Story branches live until done, so keep them short-lived; the plan's first milestone of every stream starts by syncing with `main`.

## Stream guidelines

- **1 stream** by default. Use 2–3 only when work can proceed in parallel without a hard prerequisite (UI against an agreed API contract vs. the API itself; infra vs. app code).
- A stream must be ownable by one person or agent.
- If stream 2 needs something from stream 1, either put both in one stream or mark the dependency (`Stream 2 → BLOCKED BY Milestone 1.1`). Prefer agreeing the contract in the tech spec so streams can run against it.

## Milestone guidelines

- 1–3 milestones per stream (fewer is better); each produces a demonstrable result.

## Issue guidelines

- One deliverable the user could demo or review.
- Issues that change production code **must** include a task whose title starts with `Write tests for …` (or `Add tests for …`).
- Pure docs/config issues may omit a test task; say so (`Tests: not applicable — docs only`).
- Link the tech-spec section(s) the issue implements under **Spec**. An issue with no spec link for a non-trivial contract is a smell — flag it.

## Task guidelines

- Completable in one session (about 1–4 hours).
- Action verbs: "Create", "Implement", "Write", "Configure".
- Specific: "Write unit tests for auth middleware", not "Test authentication".

## Acceptance criteria (required on every task)

Observable, 2–5 bullets:

- Good: "Given a valid token, `POST /login` returns 200 and a session cookie"
- Good: "Unit tests for `parse_branch` cover empty input and duplicate IDs; `mix test` passes"
- Bad: "Works correctly" / "Done" / "Looks good"

## Dependency types

| Type | Meaning | Use when |
|------|---------|----------|
| **BLOCKED BY** | Cannot start until dependency completes | Hard prerequisite |
| **RELATED TO** | Shares context or outputs | Can overlap; coordinate |
| **NEXT** | Natural next step | Soft ordering |

Use the same labels between tasks, issues, milestones, streams, and stories (`US-2 → BLOCKED BY US-1`, `Stream 2 → BLOCKED BY Milestone 1.1`). In plan files the soft-order label is written `NEXT after`.
