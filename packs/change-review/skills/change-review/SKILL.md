---
name: change-review
description: Generates a GitHub-PR-style HTML review page (pure HTML/CSS/JS, file-by-file carousel) that explains every change Claude made in a turn — why it was done, why it matters, what changed, its impacts, where it touches, where it can break and where the user should look — overall and per file, with line comments. Use whenever the change-review Stop hook blocks with "[change-review]", when the user asks to "review/explain my changes", "generate the change review page", "revisão das mudanças", "explica o que você mudou", or wants a review page for uncommitted work or a whole branch (`--base`). Also covers independent clean-session reviews and second opinions (`write --uncommitted`, `second-opinion`), listing, opening, skipping and cleaning review pages (they are auto-deleted after git push). Explanations in Brazilian Portuguese by default; English only when the user's request was in English.
---

# change-review

Every turn in which Claude changes files in a git repo ends with an HTML review page the user can
read like a GitHub PR: an overview slide answering the 7 questions, then one slide per file with
the same questions, a risk label, the diff, and inline line comments. Navigation is a carousel
(← → / j k, sidebar tree, dots), with a per-file "Visto" checkbox kept in localStorage.

```bash
CR="python3 $HOME/.claude/skills/change-review/scripts/change_review.py"
$CR prepare [--session S] [--repo P] [--base REF]   # snapshot + diff + review.json skeleton
$CR render  [--session S] [--repo P] [--dir D]      # validate, build index.html, open it
$CR list [--all] | open [--index] | skip | clean [--all] [--force] [--dry-run]
$CR write --uncommitted | --branch B | --review R   # independent review (clean `claude -p`, read-only)
$CR second-opinion [--review R]                    # independent second look at a review you wrote
```

## How it is wired (global hooks in `~/.claude/settings.json`)

| Hook | Command | Does |
|---|---|---|
| `UserPromptSubmit` | `hook user-prompt` | snapshots the cwd repo at turn start (T0); deletes reviews already pushed |
| `PreToolUse` Edit/Write/MultiEdit/NotebookEdit | `hook pre-edit` | snapshots any *other* repo right before its first edit in the turn |
| `PostToolUse` Bash | `hook post-bash` | after a `git push`, deletes reviews whose content is already in the upstream |
| `Stop` | `hook stop` | if the repo changed since T0 and no review covers the current state, blocks once with instructions — unless the turn is tiny or only generated files (see Settings) |

A snapshot is a git tree of the full working tree (tracked + untracked, honouring .gitignore) built
with a temporary index — the real index and working tree are never touched, so it also catches
edits made through Bash (`sed`, `mix format`, generators). Reviews live **outside** the repos:
`~/.claude/change-reviews/repos/<repo>-<hash>/<id>/` (`meta.json`, `diff.patch`, `review.json`,
`index.html`), plus an index of all reviews at `~/.claude/change-reviews/index.html`.

## Workflow when the Stop hook fires (or the user asks)

1. **Prepare** — run the exact `prepare` command from the hook message (it carries `--session` and
   `--repo`). It prints the file list, the review dir and, for small diffs, the diff itself;
   otherwise Read `diff.patch`. Re-running `prepare` in the same turn reuses the same review and
   keeps answers already written.
2. **Fill `review.json`** (Write the whole file). Shape:

   ```json
   {
     "lang": "pt-BR",
     "title": "Corrige contagem de eventos no dashboard",
     "summary": {
       "why": "…", "importance": "…", "what": "…", "impacts": "…",
       "where_touches": "…", "where_breaks": "…", "where_look": "…"
     },
     "files": {
       "lib/app/dashboard.ex": {
         "why": "…", "importance": "…", "what": "…", "impacts": "…",
         "where_touches": "…", "where_breaks": "…", "where_look": "…",
         "risk": "medium",
         "comments": [ { "line": 42, "side": "new", "body": "Aqui o filtro passou a…" } ]
       }
     }
   }
   ```

   - Keys are the paths `prepare` printed (new path for renames). Every listed file needs an entry.
   - Required: `title`, all 7 `summary` answers; per file `why`, `what`, `impacts`, `where_breaks`,
     `where_look` and `risk` (`low|medium|high`). `importance`/`where_touches` per file are optional
     (empty → page points to the overview) but fill them when they add something.
   - `comments`: `line` is the line number in the new file (`side: "new"`) or in the old file for
     removed lines (`side: "old"`). Use them on the lines the user should actually stop at — tricky
     logic, behaviour changes, assumptions, things you're unsure about. Lines outside the diff
     hunks are still shown, in a separate block.
   - Text supports a small markdown subset: paragraphs, `- ` / `1. ` lists, **bold**, `` `code` ``,
     ```` ``` ```` fences, `[text](https://…)`. A backticked path that is in the review, optionally
     with `:line` (`` `lib/app/dashboard.ex:42` ``), becomes a link to that file slide/line.
3. **Render** — `render --session S --repo P` (or `--dir D`). It validates and lists every missing
   field; fix and re-run. If files changed after `prepare`, it refuses — run `prepare` again
   (answers are kept), then `render`. On success it opens the page in the browser and marks the
   current state as reviewed, which satisfies the Stop hook. It opens the page only when the
   highest file risk reaches `open_min_risk` (default `medium`); otherwise it just prints the link.
4. **Finish the reply** with the `file://` link it printed (one line). If `render` also printed a
   `⚠ … segunda opinião independente` block (your own review has `medium`/`high` risk), copy that
   command line into the reply too: it starts a clean-session review that does not see your answers.
   Never run it yourself unless the user asks.

## What good answers look like

Write for a reviewer who did not watch the session. Be concrete — name functions, modules, routes,
tables, config keys, callers; no filler ("melhora o código").

- **why** — the problem/request that motivated it (bug symptom, user ask, failing test) and why this
  approach over the obvious alternative.
- **importance** — what goes wrong for users/devs/data if this is not done.
- **what** — the actual behaviour/code change, in terms of before → after.
- **impacts** — who/what behaves differently now: callers, UI, DB, API contracts, performance,
  permissions, migrations, env/config, tests.
- **where_touches** — modules, functions, routes, templates, services and repos affected (direct
  and indirect callers).
- **where_breaks** — realistic failure modes: edge cases, nil/empty data, concurrency, ordering,
  backwards compatibility, other services consuming this, demo/test mocks, things not tested.
  Say so plainly if something was not verified.
- **where_look** — a short prioritized checklist of `path:line` spots and manual checks to run.
- **risk** — `high` for auth/permissions/money/data writes/migrations/public contracts, `medium` for
  behaviour changes with limited blast radius, `low` for docs/tests/cosmetics/pure refactors.

Mechanical or generated files (lockfiles, formatting-only, seeds dumps) still need an entry —
short answers are fine ("Gerado por `mix deps.get`; nenhuma lógica alterada.").

## Language

Default **pt-BR** (`"lang": "pt-BR"`) for all text. Use English (`"lang": "en"`) only when the
user's request in that turn was written in English. The page UI labels follow `lang`.

## Other commands

- **Whole branch vs another branch** — the user runs `reviewer write --branch=qa` (shell function
  `reviewer` = this script). It compares from `merge-base(HEAD, origin/qa)` (falls back to local `qa`)
  to the working tree (`--committed-only` → HEAD), prepares the review, then runs `claude -p`
  non-interactively with `--permission-mode dontAsk` and an allow-list: Read/Grep/Glob, Edit/Write
  only on a temp copy of the review files (unattended writes under `~/.claude` are denied), and single `git log|show|diff|blame` commands. Claude does **not**
  run `render`; the script validates `review.json`, sends Claude the exact missing fields (up to 2
  fix rounds), then renders and opens the page. A new branch review replaces older ones of the same
  comparison. Options: `--fetch`, `--lang en`, `--model`, `--interactive`, `--prepare-only`.
  If you are asked (e.g. via `/change-review`) to fill a review folder that `write --prepare-only`
  created, fill its `review.json` and run `render --dir <folder>`.
- **Independent review of uncommitted work** — `reviewer write --uncommitted` (same clean, read-only
  `claude -p` runner as `--branch`, no review of yours involved). Page badge: *Segunda opinião independente*.
- **Second opinion** — `reviewer second-opinion [--review ID|DIR]` (alias `write --review R`; default:
  the latest review of the repo). It re-reviews the exact same diff in a clean session that never
  receives your `review.json`; the result is a separate page (`<id>-2nd`, `author_mode: independent`)
  and a new one replaces the older second opinion of the same review. Refused when the review is
  already independent.
- **Provenance** — `meta.json` carries `author_mode` (`self` = written by the session that made the
  change, `independent` = clean session) and, for second opinions, `second_opinion_of`. The page
  shows it as a badge; for a `self` review with `medium`/`high` risk it also shows a notice with the
  ready-to-copy command.
- **All uncommitted work** (manual, self-authored): `prepare --base HEAD`, then `render --repo .`.
- **User explicitly says no review for this turn** → `skip --session S --repo P`, then stop.
- `list [--all]`, `open [--index]` — show / reopen pages.
- `demo [--repo P] [--base REF]` — preview the page from `REF..HEAD` (default `HEAD~1`) with placeholder
  answers, written to `$TMPDIR/change-review-demo.html`; touches no state. (Opening
  `assets/review.html` directly only shows a "this is the template" hint.)
- `clean` — delete reviews whose files already match the branch upstream (what the hooks do after
  a push); `--all` for every repo; `--dry-run` previews.
- `prune [--all] [--yes] [--dry-run]` — delete ALL reviews of this repo / every project, pushed or
  not. Asks for confirmation in a terminal; non-interactive callers must pass `--yes`. Only run it
  when the user asks.

## Settings

- Pause globally: `touch ~/.claude/change-reviews/disabled` (remove to resume) or env
  `CHANGE_REVIEW_DISABLE=1`.
- `~/.claude/change-reviews/config.json` (all keys optional):

  | Key | Default | Meaning |
  |---|---|---|
  | `open` | `"risk"` | `"never"`/`false`: never open the browser · `"always"`/`true`: open after every render · `"risk"`: open only when the highest file risk is ≥ `open_min_risk`. Env `CHANGE_REVIEW_NO_OPEN=1` always wins. `reviewer open`/`demo` always open (unless never) |
  | `open_min_risk` | `"medium"` | `low`/`medium`/`high` — threshold for `open: "risk"` |
  | `min_changed_lines` | `5` | the Stop hook skips the automatic review when a turn changed fewer lines than this (generated files excluded); `0` turns every skip off. Env `CHANGE_REVIEW_MIN_LINES=0` for one run |
  | `skip_generated` | `true` | a turn that only touched generated files/lockfiles gets no automatic review |
  | `generated` | `[]` | extra globs treated as generated, on top of lockfiles (`package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `mix.lock`, `Gemfile.lock`, `poetry.lock`, `uv.lock`, `Cargo.lock`, `go.sum`, `composer.lock`), `*.min.js`, `*.min.css`, `*.map`, `*.pb.go`, `*_pb2.py`, `*.generated.*` |
  | `second_opinion_min_risk` | `"medium"` | risk from which a self-authored review shows the second-opinion notice |
  | `ignore` | `[]` | extra globs that never need a review (path or basename), e.g. `["priv/static/assets/*", "cover/*"]` |

  Skipped turns print a one-line `systemMessage`; `prepare`/`render` always work by hand, whatever
  the thresholds. Binary files are never "small".
- Hook failures never block Claude; tracebacks go to `~/.claude/change-reviews/hook-errors.log`.

## Limits

- The Stop hook asks only once per turn (`stop_hook_active`), so it can't loop.
- Repos other than the cwd are tracked only if edited through Edit/Write tools; Bash-only edits in a
  sibling repo aren't noticed — run `prepare --repo <path>` manually there.
- Auto-delete happens only after a push made *after* the review was created (the upstream sha is
  recorded at prepare time) and once the pushed contents match; it works for pushes done outside
  Claude too (checked at the next prompt). Reviews being filled by `write` are never auto-deleted.
