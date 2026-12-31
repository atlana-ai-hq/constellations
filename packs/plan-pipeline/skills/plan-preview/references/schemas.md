# JSON shapes per step

Full working examples are in `examples/<step>.json`. Read the matching one before writing.
**Bold** fields are required (render fails without them). Every text field accepts inline
markdown (`**bold**`, `` `code` ``, `[link](url)`). `(assumption)` is highlighted, and so
are `BLOCKED BY` / `RELATED TO` / `NEXT`. Fields that say *markdown* also accept tables,
lists, headings, and ```` ```mermaid ```` blocks.

Every file includes `"project": "<Name>"` (or pass `--project`).

## prd
- **problem**: string
- **personas**: `[{**name**, primary: bool, **who**, **pain**, **goal**, abandons_if}]`
- **features**: `[{**id**: "F1", **title**, persona, why}]`
- **non_goals**: `[{item, why}]` or `[string]`
- success_signal, open_questions: `[string]`, title, summary

## story-map
- **activities**: `[{id: "A1", title}]` (backbone, in time order)
- **stories**: `[{**id**: "US-1", **title**, **activity**: "A1", **release**: "MVP"|"Next"|"Later",
  rank: int (row order, top = 1), feature: "F1", as_a, i_want, so_that,
  acceptance: [string], depends_on: [{id, type: "BLOCKED BY"|"RELATED TO"|"NEXT after"}], notes: markdown}]`
- persona, releases: `[{release, stories: [ids], goal}]`, order: `[{id, note}]`,
  coverage: `[{feature, stories: [ids]}]` (derived if omitted), non_goals_respected
- PRD feature coverage is checked against the rendered `prd.json` automatically.

## tech-spec
- **sections**: `[{**key**, **title**, **status**: "draft"|"agreed"|"N/A — <reason>", summary,
  serves: ["US-1"], content: markdown (the full section body), open_questions: [string]}]`
  - keys: `boundaries`, `system-design`, `data-model`, `api-contracts`,
    `errors-edge-cases`, `security`, `ci-cd` (a missing key is a warning)
- scope, decisions: `[{id: "D1", decision, why, rejected}]`

## plan (idea-planner)
- **goal**
- **stories**: `[{**id**, **title**, **streams**, release, branch, depends_on, as_a, i_want, so_that,
  merge_gate: [string], spec: [markdown link], dependency_summary: [string]}]`
  - stream: `{**id**: "1", **name**, **milestones**, branch, purpose, parallel_with}`
  - milestone: `{id: "1.1", name, goal, depends_on, issues}`
  - issue: `{id: "1.1.1", title, description, spec: [link], tests: "required" | "not applicable — <reason>",
    tasks, dependencies: [string]}`
  - task: `{id: "1.1.1.1", title, acceptance: [string]}`. Test tasks start with "Write tests for" / "Add tests for".
- cross_story: [string]

## write (write-development-plan; render before writing any file)
- **location**: "in-project" | "sibling"
- **root**: plan folder path
- **files**: `[{**path** (relative to root), status: "new"|"update"|"unchanged"|"delete", source}]`
- notes: markdown
