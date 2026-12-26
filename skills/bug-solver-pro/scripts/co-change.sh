#!/usr/bin/env bash
# Find files that FREQUENTLY CHANGE TOGETHER with the target (a signal of hidden coupling / blast radius).
# Usage: scripts/co-change.sh <file> [commit_limit=200] [top=15]
set -euo pipefail

FILE="${1:-}"
LIMIT="${2:-200}"
TOP="${3:-15}"

if [ -z "$FILE" ]; then
  echo "Usage: $0 <file> [commit_count] [top]" >&2
  exit 1
fi

if ! [[ "$LIMIT" =~ ^[1-9][0-9]*$ && "$TOP" =~ ^[1-9][0-9]*$ ]]; then
  echo "commit_count and top must be positive integers." >&2
  exit 2
fi

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Not inside a Git repository." >&2
  exit 1
fi

# Treat names such as app/[id]/page.tsx as paths, not as patterns that also match app/i/page.tsx.
export GIT_LITERAL_PATHSPECS=1
export LC_ALL=C

WORK_DIR=$(mktemp -d "${TMPDIR:-/tmp}/bug-solver-pro-cochange.XXXXXX")
trap 'rm -rf "$WORK_DIR"' EXIT

echo "=== Files most frequently changed alongside $FILE (among the last $LIMIT commits touching it) ==="
# tformat terminates the final commit line; format can leave it unread at EOF.
git --no-pager log --follow -n "$LIMIT" --pretty=tformat:'%H' -- "$FILE" > "$WORK_DIR/commits" </dev/null
# A mistyped or uncommitted path has no history; that is not evidence of no coupling.
if [ ! -s "$WORK_DIR/commits" ]; then
  echo "No commits touch '$FILE'. Check the path (relative to the current directory) and whether it is committed." >&2
  exit 2
fi

# The oldest commit of a shallow clone lists every file in the project, which looks like coupling.
if [ "$(git rev-parse --is-shallow-repository)" = true ]; then
  echo "WARNING: shallow clone; older history is missing and the oldest commit is ignored. Run 'git fetch --unshallow' for a real answer."
  grep -vxFf "$(git rev-parse --git-path shallow)" "$WORK_DIR/commits" > "$WORK_DIR/complete" || true
  mv "$WORK_DIR/complete" "$WORK_DIR/commits"
fi

# With no input, 'git show --stdin' would report HEAD.
: > "$WORK_DIR/files"
if [ -s "$WORK_DIR/commits" ]; then
  git --no-pager -c core.quotePath=false show --stdin --pretty=format: --name-only < "$WORK_DIR/commits" > "$WORK_DIR/files"
fi

# Names from the repository root, including names before a rename: the target is not its own peer.
git --no-pager -c core.quotePath=false log --follow -n "$LIMIT" --pretty=format: --name-only -- "$FILE" </dev/null > "$WORK_DIR/target"
awk 'NR == FNR { target[$0]; next } length($0) && !($0 in target)' "$WORK_DIR/target" "$WORK_DIR/files" \
  | sort | uniq -c | sort -rn | awk -v maximum="$TOP" 'NR <= maximum' > "$WORK_DIR/result"
if [ -s "$WORK_DIR/result" ]; then cat "$WORK_DIR/result"; else echo "(none)"; fi

echo
echo "Interpretation: high counts suggest possible logic/contract coupling with $FILE."
echo "Review these files during impact analysis (templates/impact-analysis.md), even if searches did not find them."
echo "Limits: Git paths with quotes, tabs or line breaks need manual review; co-change is not proof of coupling."
