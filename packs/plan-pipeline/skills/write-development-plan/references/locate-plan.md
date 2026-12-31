# Locating the plan folder (canonical rule)

Every planning skill, `utils/*.py`, the MCP server, and `hooks/protect-plan-files.sh` resolve the plan folder the same way. First match wins.

1. **`ATLANA_PLAN_DIR`** env var, if set (absolute, or relative to the repo root).
2. **`.atlana/plan`** pointer file in the repo root: one line, a path relative to the repo root (e.g. `../atlana-plan`).
3. **`.plan/`** in the repo root (in-project mode, or a v1 plan).
4. **`../<repo>-plan/`** next to the repo, only if it contains `plan.yml` (sibling mode without a pointer).

**Repo root** = the *main* working tree, so the rule also works from git worktrees:

```bash
main_root=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
repo=$(basename "$main_root")
```

Outside git, the repo root is the current directory.

## Layout version

- `plan.yml` with `version: 2` → **v2** (stories → streams → milestones → issues).
- No `plan.yml`, but `branches/` exists → **v1** (branches → milestones → issues).
- No `plan.yml`, only `milestones/` → **v0** (pre-branch legacy).

v1/v0 plans keep working read-only with the start-* skills. They are migrated only when the user asks (see `migration.md`).

## `plan.yml`

```yaml
version: 2
location: in-project   # in-project | sibling
project: atlana        # repo basename, for humans
release: MVP           # release currently planned from the story map
```

## Modes

| | in-project | sibling |
| --- | --- | --- |
| Folder | `<repo>/.plan/` | `../<repo>-plan/` |
| Git | **Committed with the code.** Never add `.plan/` to `.gitignore` or `.git/info/exclude`. | Outside the repo; a plain folder. `git init` it only if the user asks. |
| Pointer | none needed | `.atlana/plan` containing `../<repo>-plan` |
| Worktrees | each worktree has the plan as of its branch | shared by all worktrees |
| Agent access | works everywhere | agent must be allowed outside the repo (Claude Code `--add-dir ../<repo>-plan` or `permissions.additionalDirectories`; similar settings elsewhere) |
