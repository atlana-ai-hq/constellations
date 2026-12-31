---
name: start-plan
description: >-
  Reads the plan folder, scores completed vs open stories, streams,
  milestones, issues, and tasks, checks which stories are ready to merge into
  main, then proposes the next development slice. Works with v2 story plans
  and old `.plan/branches/` plans. Use when the user says "start the plan",
  "continue the plan", "resume development", "what is next in the plan", or
  asks whether work can begin. Always confirm scope before coding. Asks about
  git worktrees when streams or stories can run in parallel. Do not invent a
  plan (idea-planner), write the plan (write-development-plan), or pick a slice
  the user already named (start-story, start-stream, start-milestone,
  start-branch).
---

# Start the plan

Resume or begin implementation from the plan folder. This skill **chooses the next slice** and hands off. It does not design a plan.

- User already named a story → **start-story**; a stream → **start-stream**; a milestone → **start-milestone**; a v1 branch → **start-branch**.

## Locate the plan

Resolve the plan folder: `ATLANA_PLAN_DIR` → `.atlana/plan` pointer (relative to the main repo root) → `.plan/` → `../<repo>-plan/` containing `plan.yml`. Main repo root: `dirname "$(git rev-parse --path-format=absolute --git-common-dir)"`.

- Not found → stop; the user needs **write-development-plan** (and the earlier pipeline skills if there is no plan in chat).
- Sibling folder unreadable → tell the user to allow it (Claude Code: `--add-dir ../<repo>-plan`).
- `plan.yml` `version: 2` → **v2**. `branches/` without `plan.yml` → **v1**. Only `milestones/` → **v0**. For v1/v0 say once that the plan uses the old layout and migration is available via **write-development-plan**; then continue in that mode.

## Phase A — Inventory (no git changes, no code)

1. Read plan `README.md` (story order, dependencies, documents status).
2. Walk the tree:
   - **v2:** every `stories/US-<S>/README.md` (merge gate), stream README, milestone README, issue file.
   - **v1:** every branch README, milestone README, issue file. **v0:** every milestone directory.
3. Score each task: `[x]` / `[X]` → done; `[ ]` → open.
4. Roll up: issue done if all tasks done (empty task list = not done; say the file is incomplete) → milestone → stream (or v1 branch) → story.
5. **v2 story states:**
   - **not started** — no tasks done
   - **in progress** — some tasks open
   - **ready to merge** — all tasks done, but merge gate boxes unchecked or streams not yet merged into the story branch
   - **merged** — story branch merged into `main` (check `git branch --merged main`), or every merge gate box checked and the user confirmed
6. Read **Depends on** / **BLOCKED BY** / **Parallel with** at every level. A slice is **blocked** if a dependency is not done.
7. Peek at git: `git branch --list 'story/*' 'stream/*' 'plan/*'`, `git worktree list`, and whether each story branch is behind `main`. Git is a hint; **checkboxes win** for task state.

## How to pick the next slice

Default policy (state it so the user can override):

1. **Close before opening.** A story that is **ready to merge** comes first: propose verifying its merge gate and merging it into `main` (the user merges, or confirms you may).
2. Continue an **in-progress** story before starting a new one. Inside it, continue the in-progress stream; else the next unblocked stream.
3. Otherwise the next unblocked story in **Story order**.
4. Inside a stream, the first not-done milestone whose dependencies are met.
5. Streams of the same story, or independent stories, that are unblocked and marked parallel are **parallel-eligible**.

v1/v0: same policy with branches → milestones (no stories, no merge gate).

If everything is merged, say the plan (release) is complete and point to the story map's next release. Do not invent work.

## Phase B — Confirm (always stop)

```markdown
## Plan status
- US-1 [Title]: merged
- US-2 [Title]: in progress — stream 1 done (ready to merge into story), stream 2 3/7 tasks open
- US-3 [Title]: not started — BLOCKED BY US-2

## Proposal
- Next: US-2 stream 2 → milestone 2.2
- Why: US-2 is in progress; stream 2 is its only open stream
- Issues this session: US-2 · 2.2.1, 2.2.2
- Git: `stream/us-2-s2-ui` off `story/us-2-create-project` (story branch is 4 commits behind main — merge main first?)
- Not doing: US-3 (blocked), US-1 (merged)
```

Always list what you will do and what you will not do.

### Worktree question

Ask when two or more slices are parallel-eligible, or the user is on one `stream/*` / `story/*` branch and the proposal is a different one:

> These can run at the same time. Use **git worktrees** so each stream has its own folder and branch? Yes / no.

- Default path: `../<repo>-wt-us-<S>-s<T>` (v1: `../<repo>-wt-branch-<B>`). Never `../<repo>-plan` — that name is reserved for the sibling plan folder.
- Never create a worktree before a yes. Never force-push or touch other worktrees' branches.

## Phase C — After confirmation only

1. Hand off to the matching skill's **Phase C** without repeating its Phase B: **start-story** (whole story), **start-stream** (one stream), **start-milestone** (one milestone), **start-branch** (v1 branch).
2. Worktrees, if approved: `git worktree add <path> -b <stream-branch> <story-branch>` (or without `-b` when the branch exists); implement in that path.
3. For a **ready to merge** story: check each merge-gate item (run tests, exercise behaviour), report pass/fail, and merge into `main` only if the user explicitly asks and every item passes.
4. **Do not commit** unless the user asks. Do not check off plan boxes unless asked.

If confirmation never comes, stay in Phase B.

## Do not

- Skip Phase B.
- Start a new story while another has open, unblocked work, unless the user overrides.
- Merge a story into `main` with open streams or failing gate items.
- Create worktrees or branches "just in case".
- Invent tasks, drop tests, or rewrite the plan.
