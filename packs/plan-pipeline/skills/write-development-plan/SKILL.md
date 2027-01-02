---
name: write-development-plan
description: >-
  Writes the agreed planning documents to disk as a plan folder (in-project
  `.plan/` or a sibling `../repo-plan/` folder, the user decides). Writes the
  PRD, story map, tech spec sections, and user stories broken into streams,
  milestones, issues, and tasks, e.g. `stories/US-1/streams/1/milestones/1/1.1.md`.
  Also migrates old `.plan/branches/` plans and moves a plan between in-project
  and sibling. Use only when the user asks to write, save, persist, migrate, or
  move the software plan. Do not use for creating any planning content — that
  is generate-prd, story-map, tech-spec, or idea-planner.
---

# Write the software plan

Step **5** of the plan pipeline. This skill **serializes**. It does not design.

```
generate-prd → story-map → tech-spec → idea-planner → write-development-plan → start-*
   prd.md       story-map.md  tech-spec/   stories/       (this skill)
```

Each document can be written as soon as it is agreed — the user does not need to finish the whole pipeline first. Save the PRD alone, then the story map later, and so on.

To implement from the plan: **start-plan** (what's next), **start-story**, **start-stream**, **start-milestone**.

## When the content is missing

- The user asks to save something that is not in the conversation and not on disk → follow the owning skill first (**generate-prd**, **story-map**, **tech-spec**, or **idea-planner**), then come back.
- Do not re-plan content that is already agreed in the conversation. Do not invent a second structure.
- Never invent a PRD, story map, or tech spec to "complete" the folder. Missing documents are shown as `missing` in the plan README.

## Step 1 — Locate or choose the plan folder

Resolve the folder with the canonical rule in [references/locate-plan.md](references/locate-plan.md): `ATLANA_PLAN_DIR` → `.atlana/plan` pointer → `.plan/` → `../<repo>-plan/` (with `plan.yml`).

**Found a v2 plan** (`plan.yml` has `version: 2`) → write into it. Do not ask again.

**Found a v1/v0 plan** (`branches/` or `milestones/` without `plan.yml`) → do **not** write v2 files next to it. Tell the user it is the old layout and offer to migrate ([references/migration.md](references/migration.md)). If they decline, stop; the old start-* flow still reads it.

**Nothing found** → ask once, with a recommendation:

> Where should the plan live?
> - **In-project** `.plan/` — committed with the code. Best for small projects (short PRD, mostly-N/A tech spec, ≤ 3 stories).
> - **Sibling** `../<repo>-plan/` — outside the repo, shared by all worktrees. Best for bigger plans, full tech specs, or parallel worktrees.

Recommend **sibling** when the plan has a real tech spec, more than ~3 stories, or the user mentioned worktrees; otherwise **in-project**. Then:

- **In-project:** create `.plan/`. It is **committed with the code**. Never add `.plan/` to `.gitignore` or `.git/info/exclude`; if it is already ignored, tell the user.
- **Sibling:** create `../<repo>-plan/` as a plain folder (run `git init` there only if the user asks). Write the pointer file `.atlana/plan` in the repo containing `../<repo>-plan`. Tell the user the agent needs access outside the repo (Claude Code: `--add-dir ../<repo>-plan` or `permissions.additionalDirectories`).

Write `plan.yml` with `version: 2` and the chosen `location`.

## Preview gate (HTML)

When you have a draft, follow the **plan-preview** skill: write it as `write` JSON
([schema](../plan-preview/references/schemas.md), [example](../plan-preview/references/examples/write.json)) and run
`python3 "<skills>/plan-preview/scripts/plan_preview.py" render write <file.json> --project "<Name>"`,
where `<skills>` is the absolute path of the folder that holds this skill's folder: the project's `.claude/skills`, or `~/.claude/skills`.
Reply with a short summary and the `file://` link, then **stop and wait**. Here the gate comes **before any file is written**: render the planned file tree (path + new/update/unchanged) after Step 1 resolves the folder.
Only after the user approves, run `… approve write --project "<Name>"` and offer to write the files (then write them).
If they ask for changes (or paste `plan-preview: CHANGES …`), revise, re-render the same step, and wait again.
Run `status` first: if a document you are about to save is `draft` or `stale` in plan-preview, tell the user and ask before saving it.

## Step 2 — Write the files

```
<plan>/
  plan.yml
  README.md                         index: goal, documents, stories, order, git model
  prd.md                            generate-prd
  story-map.md                      story-map
  tech-spec/
    README.md                       index + decisions
    boundaries.md
    system-design.md
    data-model.md
    api-contracts.md
    errors-edge-cases.md
    security.md
    ci-cd.md
  stories/
    US-1/
      README.md                     story, merge gate, spec links, streams
      streams/
        1/
          README.md                 stream purpose, git branch, milestones
          milestones/
            1/
              README.md             milestone goal, issues
              1.1.md                issue
              1.2.md
        2/
          …
    US-2/
      …
```

Templates for every file: [references/templates.md](references/templates.md). Read it before writing.

Path rule (unpadded numbers): issue `US-<S> · <T>.<N>.<M>` → `stories/US-<S>/streams/<T>/milestones/<N>/<N>.<M>.md`.

- `US-1 · 1.2.1` → `stories/US-1/streams/1/milestones/2/2.1.md`
- `US-3 · 2.1.3` → `stories/US-3/streams/2/milestones/1/1.3.md`

Only stories that idea-planner actually broke down get a `stories/US-<S>/` directory. Stories that exist only on the map (Next/Later) stay in `story-map.md`.

Never dump the whole plan into one file. Do not paste the plan back into chat.

## Content rules

- Preserve **BLOCKED BY** / **RELATED TO** / **NEXT after** exactly. Cross-link with relative paths.
- Every task has **Acceptance criteria** (2–5 observable bullets). If the chat plan omitted them, derive them from the task text; do not invent features.
- If **Tests:** is `required`, one task **must** be a write-tests task. Do not persist a code-changing issue without it.
- Every story README has a **Merge gate** with checkboxes, taken from the story's acceptance criteria.
- Every issue has a **Spec** line (links into `tech-spec/`, or `none`).
- Every tech-spec section file exists, even if `Status: N/A — <reason>`.
- Keep the plan `README.md` in sync: documents status, stories table, story order.

## Updating an existing v2 plan

- Same plan, updated: overwrite matching files; delete issue/milestone/stream files the new plan dropped.
- New stories: add `stories/US-<next>/`; never renumber existing stories or tasks.
- Keep checkbox state (`[x]`) on tasks and merge gates that still exist.
- Different plan already on disk and the user did not say replace it: ask first.
- Do not delete files outside the plan folder, except `.atlana/plan` during a move the user asked for.

## Migrate or move

Only when asked — follow [references/migration.md](references/migration.md):

- v1 `.plan/branches/` or v0 `.plan/milestones/` → v2 (whole old plan becomes `US-1`, old branches become streams, IDs keep their numbers, mapping table in README).
- In-project ↔ sibling.

## After writing

Reply with:

1. The plan folder and mode (`in-project` / `sibling`).
2. The tree of paths created, updated, or deleted.
3. Anything missing (`prd.md missing — run generate-prd when ready`).
4. For sibling mode: the reminder about agent access.
5. **Suggest a private plan repo.** Offer to version the plan in its own **private** GitHub repo named `<project_name>-plan` (kebab-case, e.g. `lift-log-plan`), so the plan has history and can be shared across machines and worktrees. Show the command and wait for a yes; never create it on your own:

   ```bash
   gh repo create <owner>/<project_name>-plan --private --source <plan-folder> --remote origin --push
   ```

   Use only the auth the machine already has (`gh auth login` or SSH); never put a token in a remote or file.
6. **If the user accepts:** in the plan folder run `git init` (if needed), make the first commit (`docs: initial plan`), create the private repo, and push. Suggest the sibling layout (`../<project_name>-plan/` plus the `.atlana/plan` pointer) when the plan currently lives in-project, since a separate repo cannot share the code repo's `.plan/`. Report the repo URL. If the user declines, leave everything local.

Do not reprint the full plan unless asked.
