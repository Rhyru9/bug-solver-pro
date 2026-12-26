#!/usr/bin/env bash
# Inspect file history: change dates, authors, and commit messages.
# Usage: scripts/file-history.sh <file> [commit_count=15]
set -euo pipefail

FILE="${1:-}"
N="${2:-15}"

if [ -z "$FILE" ]; then
  echo "Usage: $0 <file> [commit_count]" >&2
  exit 1
fi

if ! [[ "$N" =~ ^[1-9][0-9]*$ ]]; then
  echo "commit_count must be a positive integer." >&2
  exit 2
fi

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Not inside a Git repository; history is unavailable." >&2
  exit 1
fi

# --no-pager: avoid interactive pagers. </dev/null: prevent Git from reading stdin.
# awk reads to the end; head would close the pipe early and abort the script under pipefail.
# Literal pathspecs: app/[id]/page.tsx must not also match app/i/page.tsx.
G() { git --no-pager --literal-pathspecs "$@" </dev/null; }

# A mistyped or uncommitted path must not look like a file with an empty history.
if [ -z "$(G log --follow -n 1 --pretty=format:'%h' -- "$FILE")" ]; then
  echo "No commits touch '$FILE'. Check the path (relative to the current directory) and whether it is committed." >&2
  exit 2
fi

if [ "$(G rev-parse --is-shallow-repository)" = true ]; then
  echo "WARNING: shallow clone; older commits and authors are missing. Run 'git fetch --unshallow' for the full history."
fi
echo "=== Last $N commits touching $FILE ==="
G log --follow -n "$N" --date=short --pretty=format:'%h  %ad  %an  %s' -- "$FILE"
echo
echo
echo "=== Change statistics ==="
G log --follow -n "$N" --stat --pretty=format:'--- %h %s' -- "$FILE" | awk 'NR <= 120; END { if (NR > 120) print "(showing 120 of " NR " lines; lower commit_count)" }'
echo
echo "=== Contributors (top 5 by commits, including before a rename) ==="
G log --follow --pretty=tformat:'%aN' -- "$FILE" | LC_ALL=C sort | uniq -c | LC_ALL=C sort -rn | awk 'NR <= 5'
echo
QUOTED=$(printf '%q' "$FILE")
case "$FILE" in *[]*?[]*) SPEC=$(printf '%q' ":(literal)$FILE") ;; *) SPEC=$QUOTED ;; esac
echo "Follow-up commands:"
echo "  git blame -w -C -C -C $QUOTED          # line authors/dates (ignore whitespace and moved code)"
echo "  git log -S'<text>' -- $SPEC          # when specific text was added/removed"
echo "  git log -p -n 3 -- $SPEC             # recent commit diffs"
echo "  git bisect start && git bisect bad && git bisect good <commit>   # find the causal commit"
