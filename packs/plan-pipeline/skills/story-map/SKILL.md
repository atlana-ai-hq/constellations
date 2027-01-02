---
name: story-map
description: >-
  Builds a user story map from an agreed PRD. The horizontal backbone is the
  user's journey in time order, and the vertical ribs stack user stories under
  each step from must-have at the top to nice-to-have at the bottom, cut by
  release lines (MVP, next, later). Use when the user asks for user stories, a
  story map, the backbone, release slices, or "what does the user do step by
  step". Step 2 of the plan pipeline. Do not use for the PRD (generate-prd),
  technical design (tech-spec), the work breakdown (idea-planner), or writing
  files to the plan folder (write-development-plan).
---

# Story map

Step **2** of the plan pipeline:

```
generate-prd → story-map → tech-spec → idea-planner → write-development-plan → start-*
```

Input: an agreed **PRD** (in chat or `prd.md` in the plan folder). If there is none, offer **generate-prd** first; for a tiny project the user may skip it, then ask the four PRD questions inline and note "no PRD".

Present the map as an **HTML preview page** (see *Preview gate*) with a short summary in the conversation. Do not write plan files (that is **write-development-plan**, which saves `story-map.md`).

## The two axes

- **Horizontal — the backbone (time and workflow).** The high-level **activities** a user goes through from opening the product to reaching their goal, left to right in the order they happen. Verbs, user's language: *Sign up → Create project → Invite team → Track work → Review progress*. 4–8 activities. The backbone has no priority; it is the narrative.
- **Vertical — the ribs (priority and depth).** Under each activity, stack **user stories**. The top row is the absolute minimum to walk the backbone end to end; each row down is less essential. Bottom = nice-to-have.

Then draw **release lines** across the ribs:

- **MVP** — the thinnest set of stories that lets the primary persona walk the **entire** backbone once. Every activity needs at least one MVP story (a "walking skeleton"), even if crude.
- **Next** — the next release.
- **Later** — parked.

MVP stories must cover every PRD MVP feature (`F1`, `F2`, …). PRD **non-goals** never appear above **Later**.

## Process

1. Read the PRD. List personas, MVP features, non-goals.
2. Walk the primary persona's journey with the user → draft the backbone. Confirm it before writing stories.
3. Under each activity, brainstorm stories, then order them top-to-bottom by necessity.
4. Draw the MVP line. Check: can the persona complete the whole journey using only MVP stories? If not, move a story up or split one.
5. Check coverage: every PRD MVP feature has ≥1 MVP story; no non-goal is above **Later**.
6. Write story cards for MVP stories (and Next if the user wants). Later stories may stay one-liners.
7. Ask the user to confirm the map and the MVP line.

## Story rules

- **Vertical slice.** A story delivers user-visible value through every layer it needs (UI, API, data). "Create the database tables" is a task, not a story.
- **INVEST.** Independent, negotiable, valuable, estimable, small, testable.
- **Small enough to be one git branch.** Each story becomes its own integration branch and merges to `main` only when complete. If a story would take more than ~1–2 weeks, split it (by workflow step, by rule, by data variation, happy path first).
- **IDs are stable**: `US-1`, `US-2`, … in MVP order. Never renumber after the map is saved; new stories get the next free number.

## Output format

````markdown
# Story map: <Product>

**Primary persona:** <Name>  ·  **PRD:** [prd.md](prd.md)

## Backbone
| A1 <Activity> | A2 <Activity> | A3 <Activity> | A4 <Activity> |
| --- | --- | --- | --- |
| **US-1** <title> | **US-2** <title> | **US-3** <title> | **US-4** <title> |
| **US-5** <title> | | **US-6** <title> | |
| ─── MVP ─── | ─── MVP ─── | ─── MVP ─── | ─── MVP ─── |
| US-7 <title> | US-8 <title> | | US-9 <title> |
| ─── Next ─── | ─── Next ─── | ─── Next ─── | ─── Next ─── |
| US-10 <title> | | US-11 <title> | |
| ─── Later ─── | | | |

## Releases
| Release | Stories | Goal |
| --- | --- | --- |
| MVP | US-1 … US-6 | <primary persona completes the journey once> |
| Next | US-7 … US-9 | … |
| Later | US-10 … | … |

## Story order (MVP)
1. US-1 — <why first>
2. US-2 — BLOCKED BY US-1
3. US-3 — RELATED TO US-2
…

## Stories

### US-1: <Title>
- **Activity:** A1 <Activity>  ·  **Release:** MVP  ·  **PRD feature:** F1
- **As a** <persona>, **I want** <action>, **so that** <outcome>.
- **Acceptance criteria:**
  - Given <state>, when <action>, then <observable result>.
  - Given …, when …, then … (failure / edge case)
- **Depends on:** None | US-n (BLOCKED BY / RELATED TO / NEXT after)
- **Notes:** <constraints, open questions>

### US-2: …
````

Acceptance criteria are 2–5 Given/When/Then bullets, at least one covering a failure or edge case.

## Coverage check (include under the map)

```markdown
## Coverage
| PRD feature | Stories |
| --- | --- |
| F1 | US-1, US-5 |
| F2 | US-3 |
- Non-goals respected: yes | <which one leaked and where it moved>
```

## Preview gate (HTML)

When you have a draft, follow the **plan-preview** skill: write it as `story-map` JSON
([schema](../plan-preview/references/schemas.md), [example](../plan-preview/references/examples/story-map.json)) and run
`python3 "<skills>/plan-preview/scripts/plan_preview.py" render story-map <file.json> --project "<Name>"`,
where `<skills>` is the absolute path of the folder that holds this skill's folder: the project's `.claude/skills`, or `~/.claude/skills`.
Reply with a short summary and the `file://` link, then **stop and wait**. The board view (backbone × MVP/Next/Later lanes) is the review surface; first run `status` to confirm the PRD is approved.
Only after the user approves, run `… approve story-map --project "<Name>"` and offer **tech-spec**.
If they ask for changes (or paste `plan-preview: CHANGES …`), revise, re-render the same step, and wait again.


## After agreement

Offer the next step: *"Next is the tech spec — boundaries, design, data model, APIs, errors, security, CI/CD — scoped to the MVP stories."* → **tech-spec**. For a tiny project the user may skip straight to **idea-planner**.
