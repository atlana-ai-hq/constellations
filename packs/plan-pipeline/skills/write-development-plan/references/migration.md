# Migrating a v1 / v0 plan to v2

Only when the user asks ("migrate the plan", "upgrade .plan"). Never automatically.

## v1 → v2 (`.plan/branches/<B>/…`)

A v1 plan has no stories, so the whole v1 plan becomes **one story** and each v1 branch becomes a **stream**:

| v1 | v2 |
| --- | --- |
| `.plan/README.md` goal | `US-1` story statement (ask the user to confirm the wording and merge gate) |
| `branches/<B>/` | `stories/US-1/streams/<B>/` |
| `branches/<B>/milestones/<N>/<N>.<M>.md` | `stories/US-1/streams/<B>/milestones/<N>/<N>.<M>.md` (same file name) |
| Issue `B.N.M`, task `B.N.M.K` | `US-1 · B.N.M`, `US-1 · B.N.M.K` (numbers unchanged) |
| git `plan/branch-<B>` | `stream/us-1-s<B>-<slug>`; story branch `story/us-1-<slug>` |

Steps:

1. Read the whole v1 tree. Keep every checkbox state (`[x]` stays `[x]`).
2. Ask the user: in-project or sibling (default: keep in-project, since the plan is already there).
3. Write the v2 tree, add `plan.yml`, add `stories/US-1/README.md` with a merge gate derived from the v1 goal (marked "(assumption)").
4. Add an **ID mapping** table to the plan `README.md` (`v1 1.2.1 → US-1 · 1.2.1`, `v1 git plan/branch-1 → stream/us-1-s1-…`).
5. Remove `branches/` (and any `milestones/` at the root). Do not leave both trees.
6. Do not rename existing git branches. Tell the user which v1 git branches exist and that renaming them is their call.
7. `prd.md`, `story-map.md`, `tech-spec/` do not exist yet — say so and offer **generate-prd** / **story-map** / **tech-spec**; never invent them.

## v0 → v2 (`.plan/milestones/<N>/` only)

Same as v1 with a single stream: `milestones/<N>/` → `stories/US-1/streams/1/milestones/<N>/`. Old issue `N.M` → `US-1 · 1.N.M`; list the mapping in the README.

## Moving between in-project and sibling

When the user asks to move the plan:

- **in-project → sibling:** copy `.plan/` to `../<repo>-plan/`, set `location: sibling` in `plan.yml`, write `.atlana/plan`, then remove `.plan/` from the repo (the user commits the removal). Remind them to give the agent access to the sibling folder.
- **sibling → in-project:** copy to `.plan/`, set `location: in-project`, delete `.atlana/plan`, leave the sibling folder in place and tell the user they can delete it.
