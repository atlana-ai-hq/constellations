---
name: start-branch
description: >-
  Starts implementing a whole plan-branch from an old (v1) plan laid out as
  `.plan/branches/B/` with no `plan.yml` (every milestone on that stream).
  Reads the plan, confirms with the user, then creates a git branch and applies
  the issues. Use when the user says "start branch 1" or "develop branch 2" on
  a v1 plan. For v2 plans with user stories use start-story or start-stream.
  Do not use for a single milestone (start-milestone), to invent a plan
  (idea-planner), or to write or migrate plan files (write-development-plan).
---

# Start a branch (v1 plans)

> **Legacy layout.** This skill serves v1 plans (`.plan/branches/<B>/`, no `plan.yml`). If the plan folder has `plan.yml` with `version: 2`, there are no plan-branches: say "start branch" now means a **stream** and follow **start-stream** (one stream) or **start-story** (whole story). Offer migration via **write-development-plan** when the user wants the new layout.

Implements **one plan-branch** already specified under `.plan/branches/<B>/`. That means **all milestones on that branch**, in README order.

`idea-planner` designs the plan. `write-development-plan` writes it to `.plan/`. **start-milestone** executes a single milestone (`B.N`). This skill executes the **whole stream**.

## Trigger

Examples: `start branch 1`, `start the branch 2`, `develop branch 1`, `start branch auth`.

Parse branch `B` (number or name matching `.plan/branches/<B>/` or the title in that README).

- If `B` is missing, ask which branch before reading files.
- If they said `start milestone …`, do **not** use this skill — follow **start-milestone**.

## Phase A — Read (no git branch, no code)

Do these steps in order. Do not create a git branch, edit application code, or run formatters yet.

1. Confirm `.plan/` exists. Read `.plan/README.md` (branch map, parallel work, blockers). If `.plan/` is missing, stop: the user needs **write-development-plan** first.
2. If `.plan/branches/` is missing, stop. Tell them the plan is legacy (`.plan/milestones/` only) and they should either run **write-development-plan** to migrate, or use **start-milestone** for a numbered milestone.
3. Confirm `.plan/branches/<B>/` exists. Read `README.md` (Purpose, Depends on, Parallel with, milestone list).
4. For **each** milestone listed, read `.plan/branches/<B>/milestones/<N>/README.md` and **every** issue file in that directory.
5. Treat those files as source of truth. Collect issues in milestone README order, then task dependency order (**BLOCKED BY** / **RELATED TO** / **NEXT after**).
6. Note **Tests** and **Acceptance criteria** on each task. Do not drop test tasks.

If **Depends on** names another branch or milestone, record that in the confirmation. Do not refuse solely because older checkboxes are unchecked unless the user asked to respect that strictly.

## Phase B — Confirm (stop here)

After reading, reply with a short confirmation. **Wait for the user.** Do not create a git branch or apply until they explicitly confirm (yes, go, start, proceed).

Include:

- Branch `B` and title
- Purpose (one or two sentences)
- Milestones you will implement, in order
- Issues in order (ids + titles)
- Test tasks you will honor
- Proposed **git** branch name
- Blockers and what can stay parallel on other plan-branches

Ask: whether you can start.

### Git branch naming

- Default: `plan/branch-<B>` (example: `plan/branch-1`)
- If that git branch exists, reuse it unless the user wants a new name

## Phase C — After confirmation: git branch, then apply

Only after confirmation:

1. Create and check out a git branch from the repo’s current default (`main` / `master`), unless already on a dedicated branch the user named.
   - Use the name from Phase B.
   - Call `SetActiveBranch` with that name after creating it, if the tool exists.
2. Apply every listed milestone on this plan-branch, issues in order, tasks in dependency order. Match issue files (paths, tests, acceptance criteria).
3. **Tests are not optional.** If an issue says **Tests: required**, implement the write-tests task and run the project test command when it is cheap. A task is not done if its acceptance criteria are unmet.
4. Stay inside this plan-branch. Do not pull in other plan-branches except a tiny hook an issue explicitly requires.
5. Follow the project’s own agent/repo rules. **Do not commit** unless the user asks.
6. When the branch’s listed issues are done (or you must stop), summarize what landed vs what is still open, and which acceptance criteria are unmet. Do not check off `.plan/` boxes unless the user asks to update the plan.

If confirmation never comes, stay in Phase B.

## Do not

- Skip Phase B.
- Implement from chat memory if `.plan/branches/<B>/` exists — the files win.
- Rewrite the plan, drop test tasks, or skip acceptance criteria.
- Start a different plan-branch than requested.
- Execute only one milestone when the user asked for the whole branch (that is **start-milestone**).
- Put unrelated parallel plan-branches on the same git branch unless the user asked to combine them.
