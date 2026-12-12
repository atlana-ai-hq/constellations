# Installing change-review

Requires Claude Code, git and python3.

1. Unzip and copy the skill folder:

   ```sh
   mkdir -p ~/.claude/skills
   cp -R change-review ~/.claude/skills/
   ```

2. Add the hooks: merge the `hooks` entries from `install/settings-hooks.json`
   into `~/.claude/settings.json`. If you already have hooks for the same
   events (UserPromptSubmit, PreToolUse, PostToolUse, Stop), append these
   entries to those arrays instead of replacing them. Or just ask Claude Code:
   "merge ~/.claude/skills/change-review/install/settings-hooks.json into my
   ~/.claude/settings.json".

3. Optional: add the `reviewer` command to your shell:

   ```sh
   cat ~/.claude/skills/change-review/install/shell-snippet.zsh >> ~/.zshrc
   source ~/.zshrc
   ```

4. Restart Claude Code (hooks load at startup). Check it with `reviewer demo`.

Optional: `~/.claude/change-reviews/config.json` controls when the page opens
(`"open": "risk"` by default) and which small turns are skipped (`min_changed_lines`).
Existing configs keep working; see `TUTORIAL.md` → Settings.

Updating: copy the skill folder again (step 1; `cp -R` overwrites the files, your
`~/.claude/change-reviews/` reviews and config are untouched). Hooks and shell snippet do not change.

Usage and uninstall: see `TUTORIAL.md`.
