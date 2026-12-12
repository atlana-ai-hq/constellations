# reviewer — tutorial

`reviewer` turns every change Claude makes into a **review page you can read like a GitHub pull
request**: an overview plus one slide per file, each answering *why*, *what* and *where*, with the
diff and comments pinned to specific lines.

- [Why use it](#why-use-it)
- [When to use it](#when-to-use-it)
- [Quick start](#quick-start)
- [How it works](#how-it-works)
- [Reading a review page](#reading-a-review-page)
- [Commands and options](#commands-and-options)
- [Common workflows](#common-workflows)
- [Settings](#settings)
- [Where things live](#where-things-live)
- [Troubleshooting](#troubleshooting)
- [Limits](#limits)
- [Uninstall](#uninstall)

---

## Why use it

When an AI edits your code, the risk isn't only bugs — it's **changes you approve without really
understanding them**. A raw diff tells you *what* lines moved, not *why*, what else depends on
them, or where to look first. `reviewer` makes Claude answer, for the change as a whole and for
every file:

| Group | Questions |
|---|---|
| **Por quê / Why** | Why did I make this change? · Why does it matter? |
| **O quê / What** | What changed? · What are the impacts? |
| **Onde / Where** | Where does it touch? · Where can it break? · Where should you look? |

Each file also gets a **risk level** (low / medium / high) and **line comments** on the spots that
deserve attention. You get:

- **Faster, safer reviews** — start from the high-risk files and the "where should you look" list
  instead of reading everything top to bottom.
- **Explanations you can verify** — every claim sits next to the diff it describes.
- **A record per turn** — each round of changes gets its own page, so you can review step by step.
- **Zero clutter** — pages live outside your repos and are deleted automatically after you push.

## When to use it

| Situation | What to do |
|---|---|
| Claude just changed files in a git repo | Nothing — the page is created automatically at the end of the turn |
| You want to re-read the last explanation | `reviewer-open` |
| You're about to open a PR / push a branch | `reviewer write --branch=qa` for a review of the whole branch |
| A teammate's branch landed locally and you want a guided tour | Check it out, then `reviewer write --branch=qa` |
| Trivial change, you don't want a page this time | Tell Claude "no review for this one" |
| You're doing a big exploratory session and want silence | Pause it (see [Settings](#settings)) |
| Old pages piling up | `reviewer clean` (pushed ones) or `reviewer prune` (everything) |

It's **not** a replacement for tests or for reading the code — it's a map that tells you where to
read carefully.

## Quick start

```bash
reviewer --help          # short overview of every command
reviewer demo            # preview the page using your last commit (sample answers)
```

Then just work with Claude as usual. When a turn ends with file changes, Claude writes the
explanations and the page opens in your browser. Later:

```bash
reviewer-open            # latest review of the repo you're in
reviewer-index           # list of all pending reviews, across projects
reviewer write -b qa     # full review of this branch compared with qa
reviewer write --uncommitted   # independent review of everything uncommitted
reviewer second-opinion  # independent second look at the latest review
```

> `reviewer` is a shell function in `~/.zshrc` that runs
> `python3 ~/.claude/skills/change-review/scripts/change_review.py`. The aliases
> `reviewer-open`, `reviewer-index` and `reviewer-list` are shortcuts. Type `reviewer` + Tab to
> see them.

## How it works

```
 you send a prompt ──► hook takes a snapshot of the repo (T0)
        │
 Claude edits files (Edit/Write tools, sed, mix format, generators… all count)
        │
 Claude tries to finish ──► hook compares the repo with T0
        │                     ├─ nothing changed ─────────────► turn ends normally
        │                     └─ changed, no review yet ──────► Claude is asked (once) to write it
        ▼
 Claude: prepare → fills review.json → render ──► page opens in the browser
        │
 you push ──► hook sees the content is on the remote branch ──► page deleted
```

- A **snapshot** is a git tree of the whole working tree (including untracked files, respecting
  `.gitignore`), built with a temporary index. Your real index, staging area and files are never
  touched.
- A turn's page covers **only what changed during that turn** — edits you made before sending the
  prompt are not attributed to Claude.
- Claude is asked **once per turn**, so it can never get stuck in a loop.
- Everything is pt-BR by default; if your request in that turn was in English, the page can be in
  English (labels included).

The four Claude Code hooks are in `~/.claude/settings.json`:

| Hook | When | Does |
|---|---|---|
| `UserPromptSubmit` | you send a prompt | snapshot of the current repo; removes reviews already pushed |
| `PreToolUse` (Edit/Write/MultiEdit/NotebookEdit) | before Claude edits a file in another repo | snapshot of that repo |
| `PostToolUse` (Bash) | after a `git push` run by Claude | removes reviews already pushed |
| `Stop` | Claude finishes a turn | asks for the review if there are unexplained changes |

## Reading a review page

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Revisão de mudanças / meu-app  feat/painel-e-contas          │
│ Atualiza seeds e corrige dashboard/eventos                         Tema: auto│
│ ● Aguardando sua revisão  Claude alterou 23 arquivos em … · base … · gerado …│
│ [Visão geral] [Arquivos alterados 23]                         +327 −59 ■■■■■ │
├────────────────────┬─────────────────────────────────────────────────────────┤
│ 3 de 23 vistos 13% │ ← Anterior      Arquivo 4 de 23 — lib/…/list.ex   Próximo →│
│ [Filtrar arquivos] │ ┌ M lib/…/list.ex   +2 −1  Risco médio  [Copiar] [✓ Visto]│
│ ☰ Visão geral      │ │ (C) Claude comentou neste arquivo                      │
│ lib/…/             │ │  POR QUÊ          │ O QUÊ           │ ONDE              │
│  M list.ex   ● ✓   │ │  …                │ …               │ … (breaks / look) │
│  A categories.ex ● │ ├────────────────────────────────────────────────────────┤
│  …                 │ │  12  12   def foo …                                     │
│                    │ │      13 + new line            ◄ line comment below      │
└────────────────────┴─────────────────────────────────────────────────────────┘
```

- **Provenance badge** — next to the base in the header: *Autoria própria / Self-authored* (written
  by the same Claude session that made the change, so it may repeat its assumptions) or
  *Segunda opinião independente / Independent second opinion* (written by a clean, read-only
  `claude -p` session that never saw the author's explanations). When a self-authored review has
  `medium` or `high` risk, the overview starts with a notice and a **Copiar comando** button for
  the command that asks for the independent review; `render` prints the same command in the terminal.
- **Overview slide** — the 7 answers for the whole change, risk counts, and a table of files
  (click a row to jump to it).
- **File slides** — the 7 answers for that file (if "why it matters" or "where it touches" is
  empty, it points back to the overview), risk badge, diff, and Claude's line comments under the
  lines they refer to. Comments on lines outside the diff hunks appear in a separate block.
- **"Onde pode quebrar?"** is highlighted red and **"Onde você deve olhar?"** yellow — read those
  first.
- File paths written in the explanations (like `index_live.ex:40`) are **links** to that file and
  line.
- **Visto / Viewed** checkbox per file, with a progress bar in the sidebar and green dots in the
  carousel. Saved in your browser per review.
- **Sem quebra / Wrap lines** toggles line wrapping in the diff; **Tema** cycles auto/light/dark.
- Big diffs (> 1500 lines) are collapsed behind a "Carregar diff" button; binary files show a
  notice.

Keyboard:

| Key | Action |
|---|---|
| `→` `l` `j` | next slide |
| `←` `h` `k` | previous slide |
| `g` | overview |
| `v` | toggle "Visto" on the current file |

Clicking a line number highlights it and puts it in the URL (`#file=…&L=42`) so you can share or
bookmark the spot.

## Commands and options

General form: `reviewer <command> [options]`. Every command accepts `--help`.

### Everyday commands

#### `reviewer open` — open a review page

| Option | Meaning |
|---|---|
| *(none)* | latest rendered review of the repo you're in (alias `reviewer-open`) |
| `--repo PATH` | use another repo |
| `--index` | open the list of all pending reviews, all projects (alias `reviewer-index`) |

#### `reviewer list` — list reviews in the terminal

| Option | Meaning |
|---|---|
| *(none)* | reviews of the current repo: id, branch, number of files, title, link |
| `--repo PATH` | another repo |
| `--all` | every project (alias `reviewer-list`) |

Reviews that were prepared but never rendered show as `pendente`.

#### `reviewer write` — Claude reviews a whole branch

Compares your current branch with another branch **from the point where they diverged** (their
merge-base — the same thing a GitHub PR shows) and has Claude write the full review.

```bash
reviewer write --branch=qa
reviewer write -b qa --fetch --model sonnet
```

| Option | Meaning |
|---|---|
| `--branch BRANCH`, `-b` | **required** — branch to compare with. `qa` uses `origin/qa` when it exists (fresher than a local copy); pass `origin/x` or a local name explicitly if you prefer |
| `--repo PATH` | another repo (default: current directory) |
| `--fetch` | `git fetch origin BRANCH` first |
| `--committed-only` | ignore uncommitted changes (default: commits **+** uncommitted/untracked work) |
| `--lang pt-BR\|en` | language of the review (default `pt-BR`) |
| `--model MODEL` | Claude model (default: your Claude Code default). `sonnet`/`haiku` are cheaper/faster |
| `--interactive` | open a normal Claude session so you can watch and steer; the page is built when you exit |
| `--prepare-only` | only prepare the diff; ask Claude yourself later (`/change-review fill the review in <folder>`) |

What happens:

1. Prints the comparison (`Comparando feat/x com origin/qa (merge-base abc1234, 5 commit(s)…)`)
   and the size of the diff.
2. Runs Claude non-interactively, printing each step (`· Read diff.patch`, `· Write review.json`…).
   Claude may only **read** the repo, run single `git log/show/diff/blame` commands, and **write
   a temporary copy of `review.json`** (Claude Code blocks unattended writes under `~/.claude`, so
   `reviewer` copies the file back when Claude is done). It cannot change your code, commit or push.
3. Checks the answers. If something is missing, Claude gets the exact list to fix (up to 2
   rounds).
4. Builds the page, opens it, and prints the cost and duration. A new `write` for the same
   branch comparison **replaces** the previous one.

Cost and time grow with the size of the branch: a 2-file branch on `haiku` took ~40 s and
~US$ 0.01; a 20+ file branch on Opus takes a few minutes and costs more.

#### `reviewer write --uncommitted` — independent review of uncommitted work

Same clean, read-only runner as `--branch`, but for the working tree against `HEAD` (new files
included). Use it for a critical change that is not committed yet, or when you want a review that
did not come from the session that wrote the code. Accepts `--repo`, `--lang`, `--model`,
`--interactive`, `--prepare-only`. `--branch`, `--uncommitted` and `--review` are mutually exclusive.

#### `reviewer second-opinion` — independent second look

```bash
reviewer second-opinion                  # latest review of this repo
reviewer second-opinion --review ID      # a review id (see `reviewer list`) or its folder
reviewer write --review ID               # same thing
```

Re-reviews the **same diff** as a review Claude wrote at the end of a turn, in a clean session that
is **not given that review's answers** (no anchoring). The result is a separate page
(`<id>-2nd`, badge *Segunda opinião independente*); the original stays untouched and a newer second
opinion replaces the older one. It does not mark the turn as reviewed. Refused for reviews that are
already independent (`write --branch/--uncommitted`).

#### `reviewer demo` — preview the page

| Option | Meaning |
|---|---|
| *(none)* | page built from `HEAD~1..HEAD` with sample answers |
| `--base REF` | other range start, e.g. `--base origin/qa` |
| `--repo PATH` | another repo |

Writes `$TMPDIR/change-review-demo.html` and opens it. Saves no state and creates no review.

#### `reviewer clean` — delete reviews already pushed

| Option | Meaning |
|---|---|
| *(none)* | current repo: delete reviews whose files already match the remote branch |
| `--all` | every project |
| `--dry-run` | only show what would be deleted |
| `--repo PATH` | another repo |

This is what the hooks do automatically; you rarely need it.

#### `reviewer prune` — delete reviews, pushed or not

| Option | Meaning |
|---|---|
| *(none)* | delete **all** reviews of the current repo |
| `--all` | delete all reviews of **every** project |
| `--yes`, `-y` | don't ask for confirmation |
| `--dry-run` | only show what would be deleted |
| `--repo PATH` | another repo |

Asks `Apagar tudo isso? [s/N]` first — it can't be undone.

### Commands Claude uses (you can run them too)

| Command | Options | Meaning |
|---|---|---|
| `prepare` | `--repo`, `--session ID`, `--base REF` | capture the changes; write `meta.json`, `diff.patch` and an empty `review.json`. Without `--base` it uses the current turn's snapshot (or `HEAD` outside a Claude turn). `--base HEAD` = all uncommitted work |
| `render` | `--repo`, `--session ID`, `--dir DIR`, `--no-open`, `--force` | check `review.json`, build `index.html`, open it. Refuses if answers are missing or files changed after `prepare` (`--force` overrides both) |
| `skip` | `--repo`, `--session ID` | mark the current state as reviewed without a page (what Claude runs when you say "no review") |
| `hook` | `user-prompt` · `pre-edit` · `post-bash` · `stop` | internal entry point for the Claude Code hooks (JSON on stdin) |

Manual review of everything uncommitted, by hand:

```bash
reviewer prepare --base HEAD      # then fill the printed review.json
reviewer render                   # validates and opens
```

## Common workflows

**Normal day** — ask Claude for changes → the page opens at the end of the turn → read the
overview, then the high-risk files, tick "Visto" as you go → ask Claude follow-ups → each turn
gets its own page → push → pages disappear.

**Before opening a PR**

```bash
git checkout fix/my-branch
reviewer write -b qa --fetch
```

Read the page as if you were the PR reviewer. Paste the overview answers into the PR description
if they're useful.

**Reviewing someone else's branch**

```bash
git fetch && git checkout their-branch
reviewer write -b qa --committed-only
```

**English review for a non-Portuguese reader** — `reviewer write -b qa --lang en`, or write your
request to Claude in English.

**Small change, no page** — say "sem revisão desta vez" / "no review for this one".

**Long exploratory session** — `touch ~/.claude/change-reviews/disabled`, work, then
`rm ~/.claude/change-reviews/disabled`. Use `reviewer prepare --base HEAD` + Claude at the end if
you want one consolidated page.

**Spring cleaning** — `reviewer prune --all --dry-run`, then `reviewer prune --all`.

## Settings

| Setting | Effect |
|---|---|
| `touch ~/.claude/change-reviews/disabled` | pause everywhere (`rm` the file to resume) |
| `CHANGE_REVIEW_DISABLE=1` | pause for one shell/session |
| `CHANGE_REVIEW_NO_OPEN=1` | never open the browser automatically |
| `CHANGE_REVIEW_MIN_LINES=0` | review every turn, however small (one run) |
| `CHANGE_REVIEW_HOME=/path` | store reviews somewhere else (default `~/.claude/change-reviews`) |
| `~/.claude/change-reviews/config.json` | persistent options, see below |

```json
{
  "open": "risk",
  "open_min_risk": "medium",
  "min_changed_lines": 5,
  "skip_generated": true,
  "generated": ["db/structure.sql"],
  "second_opinion_min_risk": "medium",
  "ignore": ["cover/*", "priv/static/assets/*", "*.generated.ex"]
}
```

- `open` — when the page opens by itself after a render. `"risk"` (default): only when the highest
  file risk is ≥ `open_min_risk` (default `"medium"`), so low-risk turns don't steal focus.
  `"always"` (or `true`): every time. `"never"` (or `false`, the old setting): never.
  `CHANGE_REVIEW_NO_OPEN=1` always wins; `reviewer open` and `demo` open the page on request.
- `min_changed_lines` — turns that changed fewer lines than this (default `5`, generated files not
  counted) get no automatic review; Claude is not blocked and you see a one-line notice. `0` disables
  every skip. Binary changes are never skipped. `reviewer prepare --base HEAD` still works by hand.
- `skip_generated` — turns that only touched lockfiles/generated files (default `true`) are skipped.
  `generated` adds your own globs to the built-in list (lockfiles, `*.min.js`, `*.map`, `*.pb.go`…).
- `second_opinion_min_risk` — risk from which a self-authored review offers the second-opinion command.
- `open: false` and `open: true` from older configs keep working.
- `ignore` — extra glob patterns (on the path or the file name) that never need a review. Always
  ignored: `erl_crash.dump`, `*.log`, `.DS_Store`, `*.swp`, `*~`, `*.orig`, `*.rej`, plus anything
  in `.gitignore`.

## Where things live

```
~/.claude/skills/change-review/
├── SKILL.md                     instructions Claude follows
├── TUTORIAL.md                  this file
├── scripts/change_review.py     the CLI behind `reviewer` and the hooks
└── assets/review.html           page template (opening it directly shows a hint)

~/.claude/change-reviews/
├── index.html                   list of all pending reviews
├── config.json                  your settings (optional)
├── disabled                     pause flag (optional)
├── hook-errors.log              hook errors, if any
├── state/                       per-session turn snapshots (auto-pruned after 14 days)
└── repos/<repo>-<hash>/<id>/
    ├── meta.json                files, stats, per-file diffs (written by the script)
    ├── diff.patch               full diff
    ├── review.json              the explanations (written by Claude)
    └── index.html               the page
```

Nothing is written inside your repositories. The snapshots add unreferenced objects to `.git`,
which git's normal garbage collection removes after about two weeks.

## Troubleshooting

| Problem | Fix |
|---|---|
| No page after Claude changed files | Hooks load at Claude Code start — restart it. Check `~/.claude/change-reviews/hook-errors.log`. Changes in a *different* repo made only through shell commands aren't detected — run `reviewer prepare --repo <path>` and ask Claude to fill it |
| Claude asked for a review I didn't want | Say "no review for this one" (it runs `skip`), or pause it |
| Page didn't open in the browser | `reviewer-open`; check `CHANGE_REVIEW_NO_OPEN` / `"open": false` |
| `branch 'qa' não encontrada` | `git fetch`, or `reviewer write -b qa --fetch` |
| `write` says the review wasn't completed | Run it again, use `--interactive`, or `--prepare-only` and ask Claude: `/change-review fill the review in <folder>` |
| `render` says files changed after `prepare` | Run `prepare` again (answers already written are kept), then `render` |
| `render` lists missing fields | Fill them in `review.json` (paths are printed) and re-run `render` |
| Page is blank | You opened `assets/review.html` (the template). Use `reviewer demo` or `reviewer-open` |
| Pages not deleted after push | A page is deleted only after a push made **after** it was created, once the pushed content matches it; if you pushed outside Claude it happens at your next prompt. Or `reviewer clean` / `reviewer prune` |

## Limits

- Only git repositories are tracked; files outside a repo never produce a page.
- In repos other than the one Claude Code was started in, only edits made with Claude's
  Edit/Write tools are detected (shell-only edits there are missed).
- Pages are local files: to share one, send the HTML file — it's self-contained (no external
  scripts, styles or fonts).
- The answers are Claude's explanation of its own work: treat them as a guide to where to look,
  and still read the diff. For risky changes ask for `reviewer second-opinion`: a clean session
  that did not write the code is less likely to repeat the author's blind spots (it can still be wrong).

## Uninstall

1. Remove the `UserPromptSubmit`, `PreToolUse`, `PostToolUse` and `Stop` entries that call
   `change_review.py` from `~/.claude/settings.json`.
2. Delete the `# >>> change-review (Claude Code) >>>` block from `~/.zshrc`.
3. `rm -rf ~/.claude/skills/change-review ~/.claude/change-reviews`
