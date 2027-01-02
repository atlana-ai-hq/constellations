---
name: plan-preview
description: >-
  Renders each step of the plan pipeline (PRD, story map, tech spec, execution
  plan, write-to-disk) as a visual HTML/CSS/JS page and gates the pipeline on
  the user's approval. The pages have a pipeline stepper, automatic checks,
  per-item notes, and Approve / Request changes buttons. Used by generate-prd,
  story-map, tech-spec, idea-planner, and write-development-plan at the end of
  every draft. Use it directly when the user says "preview", "show it in HTML",
  "open the page", "approve the PRD/story map/...", "plan status", or pastes a
  "plan-preview APPROVE/CONTINUE/CHANGES" message. Tech-spec CONTINUE stays on
  remaining sections; full APPROVE only when all seven are agreed or N/A. Does
  not create planning content; the step skills do that.
---

# Plan preview: an HTML gate for every pipeline step

```
generate-prd → story-map → tech-spec → idea-planner → write-development-plan
    prd          story-map    tech-spec      plan              write
     ▲ render → user reviews the page → approve ▲  (only then go to the next step)
```

`<skills>` is the absolute path of the folder that holds this skill's folder: the project's
`.claude/skills` when the pack was installed there, or `~/.claude/skills`. Use the script of this copy.

```bash
PP="python3 <skills>/plan-preview/scripts/plan_preview.py"
$PP render  <step> <file.json> --project "<Name>"   # validate, build page, open browser
$PP approve <step> --project "<Name>"               # mark approved (stepper shows ✓)
$PP reopen  <step> --project "<Name>"               # back to draft
$PP status  --project "<Name>"                      # exit 3 if any rendered step is draft/stale
$PP open    [<step>] --project "<Name>"             # reopen a page
$PP list                                            # all projects + index page
```

Steps: `prd`, `story-map`, `tech-spec`, `plan`, `write`. In zsh, call it through a function or
spell out the full command, because `$PP` with arguments does not word-split there.

Pages are written to `~/.claude/plan-previews/<project-slug>/NN-<step>.html`. The overview of
all projects is at `~/.claude/plan-previews/index.html`. Nothing goes into the user's repo.

## The gate (every step skill follows this)

1. **Draft** the step's content as usual. Then write it as JSON to the scratchpad dir (or
   `/tmp` if there is none): `<scratch>/plan-preview/<step>.json`. Shapes are in
   [references/schemas.md](references/schemas.md), with full examples in `references/examples/`.
   Use the same `--project` name in every step.
2. **Render**: `render <step> <file> --project "<Name>"`. Exit 2 means required fields are
   missing, so fix the JSON and render again. Warnings are pipeline-rule checks (MVP > 5
   features, activity without an MVP story, issue without a test task…). They are shown on
   the page. Mention them, but they do not block.
3. **Reply short**: a 3–6 line summary of the step, plus the `file://` link the script printed.
   Do not paste the whole document into chat unless the user asks; the page is the review
   surface. Then ask: *"Review the page. Approve, or tell me what to change."*
4. **Stop and wait.** Do not start the next skill in the same turn.
5. **The user answers**:
   - **Tech-spec CONTINUE** (pasted `plan-preview: CONTINUE tech-spec …`, or "approve so far"):
     stay on **tech-spec**. Apply any small notes, mark reviewed sections `agreed` (or
     `N/A — <reason>`), draft the remaining sections listed in the message, re-render
     tech-spec, and wait again. **Do not** run `approve tech-spec`. **Do not** start
     idea-planner. The CLI rejects `approve tech-spec` while any section is still draft
     or missing.
   - **Full approval** ("approve", "ok, continue", "looks good", or a pasted
     `plan-preview: APPROVE …`): run `approve <step>`, apply any small notes in the
     message, and start the next step. For tech-spec this only applies once all seven
     sections are `agreed` or `N/A — <reason>`.
   - **Changes** (anything else, or a pasted `plan-preview: CHANGES …` with `[ref] note`
     lines): apply them, re-render the **same** step (the version goes up), and go back
     to 3.
6. Re-rendering an earlier step marks later **approved** steps as `stale`. Tell the user
   which ones, re-check them against the change, and re-render or re-approve them.

Before starting a step, run `status`. If an earlier step that this one depends on is
`draft` or `stale`, say so and ask whether to go back or continue anyway. The user may
skip the gate ("no preview", "skip the HTML"). Respect that for the rest of the conversation.

## The page

- **Stepper**: the five steps with their state (missing / draft / approved ✓ / stale). Each
  one links to its page.
- **Checks**: warnings from the script.
- **Step view**:
  - PRD: problem, persona cards, feature cards, success signal, non-goals.
  - Story map: backbone × release lanes; click a card for details, hover to see dependencies;
    release, order, and coverage tables.
  - Tech spec: index, decisions, and a section navigator with markdown, tables, and mermaid
    rendering.
  - Plan: stats, a tab per story with merge gate, parallel stream lanes, milestones, collapsible
    issues, and tasks with acceptance criteria and test flags.
  - Write: the file tree with new / update / unchanged status.
- **Notes dock**: 💬 on any item adds a note. *Request changes* and *Approve & continue*
  (or *Approve so far & continue* on an incomplete tech-spec) copy a ready-to-paste message
  to the clipboard. On tech-spec, if any of the seven sections is still draft or missing,
  the button copies `CONTINUE` (remaining section keys) instead of jumping to idea-planner;
  only when every section is `agreed` or `N/A` does it copy `APPROVE` → Execution plan.
  Notes are kept in the browser's localStorage per step version.
