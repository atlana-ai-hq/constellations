---
name: start-milestone
description: >-
  Starts implementing a single milestone from the plan folder. In v2 plans the
  milestone lives in `stories/US-n/streams/T/milestones/N/` and runs on its
  stream branch. Old v1 `.plan/branches/B/milestones/N/` and v0 plans are still
  supported. Reads the plan, confirms with the user, prepares the git branch,
  then applies that milestone's issues. Use when the user says "start
  milestone 1.2 of US-1", "start milestone 1.2", or "develop milestone 2.1".
  Do not use for a whole story (start-story), a whole stream (start-stream or
  start-branch), picking what is next (start-plan), or creating or writing the
  plan (idea-planner, write-development-plan).
---

# Start a milestone

Implements **one milestone** already written in the plan folder. Nothing else from its stream or story.

## Locate the plan

Resolve the plan folder: `ATLANA_PLAN_DIR` → `.atlana/plan` pointer (relative to the main repo root) → `.plan/` → `../<repo>-plan/` containing `plan.yml`. Main repo root: `dirname "$(git rev-parse --path-format=absolute --git-common-dir)"`.

Then pick the mode:

| Found | Mode |
| --- | --- |
| `plan.yml` with `version: 2` | **v2** — stories → streams → milestones |
| `branches/` without `plan.yml` | **v1** — branches → milestones |
| only `milestones/` | **v0** — legacy |
| nothing | stop; the user needs **write-development-plan** |

## Trigger and id parsing

- **v2:** `start milestone 1.2 of US-1`, `start US-1 · 1.2`, `start US-1 milestone 1.2` → story `S`, stream `T`, milestone `N` from `<T>.<N>`. If the story is omitted and the plan has exactly one story with that milestone, use it; otherwise ask.
- **v1:** `start milestone B.N` → branch `B`, milestone `N`. A single number `N` → ask, or `1.N` when there is exactly one branch.
- **v0:** `start milestone N`.
- `start story …` → **start-story**; `start stream …` → **start-stream**; `start branch …` → **start-branch** (v1) or **start-stream** (v2).

## Phase A — Read (no git, no code)

**v2**
1. Read plan `README.md`, `stories/US-<S>/README.md`, `stories/US-<S>/streams/<T>/README.md`.
2. Read every file in `stories/US-<S>/streams/<T>/milestones/<N>/`. Missing → stop and say so.
3. Read the tech-spec sections the issues link to.
4. Milestone README is the source of truth for **Goal**, **Depends on**, and the **Issues** list. For each issue: description, **Spec**, **Tests**, tasks, **Acceptance criteria**, **BLOCKED BY** / **RELATED TO** / **NEXT after**, **Blocks**.
5. Peek at git: story branch `story/us-<S>-…` and stream branch `stream/us-<S>-s<T>-…` exist? Story branch behind `main`?

**v1** — read `.plan/branches/<B>/README.md` and every file in `.plan/branches/<B>/milestones/<N>/`.
**v0** — read `.plan/milestones/<N>/`.

Note **Depends on** in the confirmation. Do not refuse solely because earlier checkboxes are unchecked unless the user asked to be strict.

## Phase B — Confirm (always stop)

Reply with:

- Milestone id and title (`US-<S> · <T>.<N>` / `<B>.<N>` / `<N>`), goal
- Issues in order (ids + titles), test tasks honored
- Anything unclear, missing, or blocked
- Git plan:
  - **v2:** work on the **stream branch** `stream/us-<S>-s<T>-<slug>` (reuse, or create from the story branch; create the story branch from `main` first if it is missing). If this is the stream's first milestone and the story branch is behind `main`, propose merging `main` into the story branch first.
  - **v1:** `plan/branch-<B>-milestone-<N>` (reuse if it exists).
  - **v0:** `plan/milestone-<N>`; mention migrating with **write-development-plan**.

Wait for an explicit yes.

## Phase C — After confirmation

1. Prepare the git branch from Phase B. Merge `main` into the story branch only if approved. Call `SetActiveBranch` when that tool exists.
2. Apply this milestone only: listed issues, tasks in dependency order, matching the issue files and tech spec.
3. **Tests are not optional.** If **Tests: required**, implement the write-tests task and run the project test command when cheap. A task is not done if its acceptance criteria are unmet.
4. Stay inside this milestone.
5. **Do not commit** unless the user asks. In v2, never merge into `main`; the stream merges into the story branch when the stream is done.
6. Summarize landed vs open and unmet acceptance criteria. Do not check off plan boxes unless asked.

## Do not

- Skip Phase B.
- Implement from chat memory when plan files exist — files win.
- Rewrite the plan, drop test tasks, or skip acceptance criteria.
- Start a different milestone, or the rest of the stream (that is **start-stream**).
- Create a per-milestone git branch in v2 (milestones share their stream branch).
