---
name: generate-prd
description: >-
  Turns a raw idea into a lean Product Requirements Document (PRD) through a
  short interview. Covers only the problem statement, user personas, MVP
  features, and non-goals. Use when the user describes something they want to
  build (an app, tool, game, website, service, feature) and the next step is
  agreeing on what we are building, or says "PRD", "product requirements",
  "what should we build". Step 1 of the plan pipeline. Do not use for the story
  map (story-map), technical design (tech-spec), the execution plan
  (idea-planner), or writing files to the plan folder (write-development-plan).
---

# Generate PRD

Step **1** of the plan pipeline:

```
generate-prd → story-map → tech-spec → idea-planner → write-development-plan → start-*
   (what)        (flow)      (how)       (work)          (disk)                 (code)
```

The PRD answers one question with one shared answer: **what are we building, for whom, and what are we not building?** It stays **lean** — four sections, one page. Anything technical (performance, security, data, APIs) belongs to **tech-spec**, not here. User stories belong to **story-map**.

Present the PRD as an **HTML preview page** (see *Preview gate*) with a short summary in the conversation. Do not write plan files. When the user approves it and asks to save, follow **write-development-plan** (it writes `prd.md` into the plan folder).

## The pitch

When the user pitches an idea, offer the PRD before any design or code:

> Before we design anything, let's spend five minutes on a lean PRD: the problem, who it's for, the MVP, and what we're **not** building. Want to?

If they decline, respect it.

## Interview (ask in small batches, not a form)

1. **Problem** — What hurts today, for whom? How do they cope right now (spreadsheet, another app, a person)? What happens if we build nothing?
2. **Personas** — Who is the primary user? Who else touches it? What would make them abandon it after a week?
3. **MVP features** — What are the 2–3 jobs the user hires this product for? Which features make it pointless if missing?
4. **Non-goals** — What will people expect that we will deliberately not build? What is tempting but out of scope?

Infer what the user did not say, and mark it **(assumption)** so they can correct it.

## Template

```markdown
# PRD: <Product Name>

## Problem statement
[2–4 sentences: who has the problem, what it costs them today, their current
workaround, and why now.]

## Personas
### <Name> (primary)
- **Who:** [one line]
- **Pain:** [what hurts today]
- **Goal:** [what they want, in their words]
- **Abandons if:** [churn trigger]

### <Name>
- …

## MVP features
| ID | Feature | Persona | Why it is MVP |
| --- | --- | --- | --- |
| F1 | [Behavior, not a label: "Log a workout in under 10 seconds"] | <Name> | [Product is pointless without it] |
| F2 | … | … | … |

**Success signal:** [one observable sign the MVP works]

## Non-goals
- [Thing we are explicitly NOT building] — [why / maybe later]
- …

## Open questions
- [Unknown + assumption made]
```

## Rules

- **Lean.** Four sections plus open questions. No NFR tables, no architecture, no stories, no timelines.
- **MVP stays small.** Past ~5 features, ask *"Which one would you cut if we shipped tomorrow?"* until it fits. Cut features go to **Non-goals** with "later".
- **Non-goals are mandatory.** At least two. They are what stops scope creep in story-map and idea-planner.
- **Feature IDs are stable** (`F1`, `F2`, …). story-map traces every story to one.
- **Fact vs. assumption.** Mark guesses; never leave a section blank — write "None" with a reason.
- **Done = agreement.** Ask *"Does this match what you pictured? What did I get wrong?"* Fix, repeat. The PRD is done when the user says yes.

## Preview gate (HTML)

When you have a draft, follow the **plan-preview** skill: write it as `prd` JSON
([schema](../plan-preview/references/schemas.md), [example](../plan-preview/references/examples/prd.json)) and run
`python3 "<skills>/plan-preview/scripts/plan_preview.py" render prd <file.json> --project "<Name>"`,
where `<skills>` is the absolute path of the folder that holds this skill's folder: the project's `.claude/skills`, or `~/.claude/skills`.
Reply with a short summary and the `file://` link, then **stop and wait**. The page is where the user reviews the PRD; do not paste the full PRD into chat unless they ask.
Only after the user approves, run `… approve prd --project "<Name>"` and offer **story-map**.
If they ask for changes (or paste `plan-preview: CHANGES …`), revise, re-render the same step, and wait again.


## After agreement

Offer the next step: *"Next is the story map — the user's journey with stories stacked by priority. Want to do it?"* → **story-map**.
