---
name: start-story
description: >-
  Starts implementing a whole user story from the plan folder
  (`stories/US-n/`, every stream and milestone). Reads the plan, confirms with
  the user, creates the story integration branch from main, then works each
  stream on its own branch off the story branch. The story merges to main only
  when every stream is merged and the merge gate passes. Use when the user says
  "start story US-1", "start US-2", "develop user story 3". Do not use for one
  stream (start-stream), one milestone (start-milestone), picking what is next
  (start-plan), or creating or writing the plan (idea-planner,
  write-development-plan).
---

# Start a story

Implements **one user story** already written in the plan folder: all of its streams, in order. The story is the unit that reaches `main`.

## Locate the plan

Resolve the plan folder: `ATLANA_PLAN_DIR` → `.atlana/plan` pointer (path relative to the main repo root) → `.plan/` → `../<repo>-plan/` containing `plan.yml`. Repo root is the **main** worktree: `dirname "$(git rev-parse --path-format=absolute --git-common-dir)"`.

- Not found → stop; the user needs **write-development-plan**.
- `plan.yml` missing (v1 `branches/` or v0 `milestones/`) → there are no stories; say so and offer **start-branch** / **start-milestone** for the old layout, or migrating with **write-development-plan**.
- Sibling folder unreadable (sandbox) → tell the user to allow it (Claude Code: `--add-dir ../<repo>-plan`).

## Trigger

`start story US-1`, `start US-2`, `develop story 3` → story `US-<S>`. If missing, ask.

## Phase A — Read (no git, no code)

1. Read plan `README.md` (story order, dependencies) and `stories/US-<S>/README.md` (statement, merge gate, spec links, streams).
2. For each stream: its `README.md`, every milestone `README.md`, every issue file.
3. Read the tech-spec sections the story and its issues link to. They are the contracts; do not contradict them.
4. Collect order: streams by dependency, milestones in README order, tasks by **BLOCKED BY** / **RELATED TO** / **NEXT after**.
5. Note test tasks and acceptance criteria; never drop them.
6. Check story dependencies (`Depends on: US-n`). If a dependency story is not merged into `main`, say so.
7. Peek at git: does `story/us-<S>-…` exist? Is it behind `main` (`git rev-list --count story…..main`)? Any `stream/us-<S>-…` branches?

## Phase B — Confirm (always stop)

Reply with:

- Story `US-<S>`, title, statement, merge gate
- Streams in order with git branch names, and which can run in parallel
- Milestones and issues per stream (ids + titles), test tasks honored
- Blockers (story dependencies, cross-stream BLOCKED BY)
- Git plan:
  - story branch `story/us-<S>-<slug>` from `main` (create, or reuse; if reused and behind `main`, propose merging `main` into it)
  - one stream branch per stream, from the story branch
- **Worktrees** — if two or more streams are parallel-eligible, ask: *"Use git worktrees so each stream has its own folder (`../<repo>-wt-us-<S>-s<T>`)? Yes / no."*
- **Commit policy** — ask: *"When a stream is done, should I commit it and merge the stream into the story branch, or stop so you do it?"* Default: stop.

Wait for an explicit yes. Do not touch git before it.

## Phase C — After confirmation

1. Create or check out `story/us-<S>-<slug>` from `main`. If approved, merge `main` into it first.
2. For each stream in order (or in parallel worktrees if approved):
   1. Create or check out `stream/us-<S>-s<T>-<slug>` from the story branch (`git worktree add <path> -b <branch> story/us-<S>-<slug>` for worktrees).
   2. Implement its milestones → issues → tasks, matching the issue files and the linked tech spec. Tests are not optional; run the project test command when cheap.
   3. When the stream's tasks are done: if the commit policy allows, commit and merge the stream into the story branch; otherwise stop, summarize, and tell the user the stream is ready to merge into `story/us-<S>-<slug>`.
   4. A stream that depends on an unmerged stream waits.
3. When every stream is merged into the story branch: check the **Merge gate** criteria one by one (run tests, exercise the behaviour). Report each as pass / fail.
4. **Never merge the story into `main` yourself** unless the user explicitly asks. If they ask while a stream is unmerged or a gate item fails, refuse and list what is missing.
5. Do not check off plan boxes unless the user asks to update the plan.
6. Summarize: streams merged, gate status, open tasks, unmet acceptance criteria.

## Do not

- Skip Phase B or commit without the commit policy allowing it.
- Merge the story into `main` with open streams or failing gate items.
- Branch stream branches from `main` (they come from the story branch).
- Implement from chat memory when plan files exist — files win.
- Rewrite the plan, drop test tasks, or work on another story.
