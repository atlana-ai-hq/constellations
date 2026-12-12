# >>> change-review (Claude Code) >>>
reviewer() { python3 "$HOME/.claude/skills/change-review/scripts/change_review.py" "$@"; }
alias reviewer-open='reviewer open'            # latest review for this repo
alias reviewer-index='reviewer open --index'   # all pending reviews
alias reviewer-list='reviewer list --all'      # list reviews of every repo
# <<< change-review (Claude Code) <<<
