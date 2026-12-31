---
name: start-stream
description: >-
  Starts implementing one stream of a user story from the plan folder
  (`stories/US-n/streams/T/`, every milestone on that stream). Reads the plan,
  confirms with the user, makes sure the story integration branch exists, then
  creates the stream branch off it and applies the issues. Use when the user
  says "start stream 2 of US-1", "start US-1 stream 1", "develop stream api".
  Do not use for a whole story (start-story), one milestone (start-milestone),
  old `.plan/branches/` plans (start-branch), picking what is next
  (start-plan), or creating or writing the plan (idea-planner,
  write-development-plan).
---

# Start a stream

Implements **one stream** (`US-<S>` stream `<T>`) on its own git branch off the story branch. The stream merges back into the story branch, never directly into `main`.

## Locate the plan

Resolve the plan folder: `ATLANA_PLAN_DIR` → `.atlana/plan` pointer (relative to the main repo root) → `.plan/` → `../<repo>-plan/` containing `plan.yml`. Main repo root: `dirname "$(git rev-parse --path-format=absolute --git-common-dir)"`.

- Not found → stop; the user needs **write-development-plan**.
- No `plan.yml` but `branches/` exists → this is a v1 plan; follow **start-branch** instead.

## Trigger

`start stream 2 of US-1`, `start US-1 stream 1`, `develop stream api` → story `US-<S>`, stream `<T>` (number or name from the stream README). If the story is missing and the plan has more than one story, ask.

## Phase A — Read (no git, no code)

1. Read plan `README.md`, `stories/US-<S>/README.md`, and `stories/US-<S>/streams/<T>/README.md`.
2. Read every milestone `README.md` and issue file in this stream. Do not load other streams except to understand named blockers.
3. Read the tech-spec sections the issues link to.
4. Order: milestones in README order, tasks by **BLOCKED BY** / **RELATED TO** / **NEXT after**. Note test tasks and acceptance criteria.
5. Check **Depends on** (other streams/milestones). If a dependency lives on an unmerged stream, say so.
6. Peek at git: story branch `story/us-<S>-…` exists? behind `main`? stream branch exists?

## Phase B — Confirm (always stop)

Reply with:

- Story `US-<S>` + stream `<T>` title and purpose
- Milestones and issues in order (ids `US-<S> · <T>.<N>.<M>` + titles), test tasks honored
- Blockers and what other streams can run in parallel
- Git plan:
  - story branch `story/us-<S>-<slug>`: exists → reuse (propose merging `main` into it if behind) · missing → create from `main`
  - stream branch `stream/us-<S>-s<T>-<slug>` from the story branch (create or reuse)
  - worktree? ask only if another stream of the same story is checked out or in progress: *"Use a worktree at `../<repo>-wt-us-<S>-s<T>`? Yes / no."*

Wait for an explicit yes.

## Phase C — After confirmation

1. Create/check out the story branch (from `main`) if needed; merge `main` into it only if approved.
2. Create/check out the stream branch from the story branch (or `git worktree add` if approved). Call `SetActiveBranch` when that tool exists.
3. Implement every milestone of this stream in order, matching the issue files and tech spec. Tests are not optional; run the project test command when cheap. A task is not done if its acceptance criteria are unmet.
4. Stay inside this stream.
5. **Do not commit** unless the user asks. When done, tell them the stream is ready to merge into `story/us-<S>-<slug>` — not into `main`.
6. Summarize landed vs open and unmet acceptance criteria. Do not check off plan boxes unless asked.

## Do not

- Skip Phase B.
- Branch from `main` or merge into `main` (streams go through the story branch).
- Work on other streams or stories.
- Rewrite the plan or drop test tasks.
