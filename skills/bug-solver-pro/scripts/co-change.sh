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

WORK_DIR=$(mktemp -d "${TMPDIR:-/tmp}/bug-solver-pro-cochange.XXXXXX")
trap 'rm -rf "$WORK_DIR"' EXIT

echo "=== Files most frequently changed alongside $FILE (among the last $LIMIT commits touching it) ==="
# tformat terminates the final commit line; format can leave it unread at EOF.
git --no-pager log --follow -n "$LIMIT" --pretty=tformat:'%H' -- "$FILE" > "$WORK_DIR/commits" </dev/null
: > "$WORK_DIR/files"
while IFS= read -r commit; do
  git --no-pager -c core.quotePath=false show --pretty=format: --name-only "$commit" >> "$WORK_DIR/files" </dev/null
done < "$WORK_DIR/commits"

# A mistyped or uncommitted path has no history; that is not evidence of no coupling.
if [ ! -s "$WORK_DIR/commits" ]; then
  echo "No commits touch '$FILE'. Check the path (relative to the current directory) and whether it is committed." >&2
  exit 2
fi

# Git prints names from the repository root, so resolve the target the same way before excluding it.
git -c core.quotePath=false ls-files --full-name -- "$FILE" </dev/null > "$WORK_DIR/target"
if [ "$(awk 'END { print NR }' "$WORK_DIR/target")" -ne 1 ]; then
  printf '%s%s\n' "$(git rev-parse --show-prefix)" "${FILE#./}" > "$WORK_DIR/target"
fi
awk 'NR == FNR { target=$0; next } length($0) && $0 != target' "$WORK_DIR/target" "$WORK_DIR/files" \
  | sort | uniq -c | sort -rn | awk -v maximum="$TOP" 'NR <= maximum' > "$WORK_DIR/result"
if [ -s "$WORK_DIR/result" ]; then cat "$WORK_DIR/result"; else echo "(none)"; fi

echo
echo "Interpretation: high counts suggest possible logic/contract coupling with $FILE."
echo "Review these files during impact analysis (templates/impact-analysis.md), even if searches did not find them."
echo "Limits: unusual Git paths and prior names across renames need manual review; co-change is not proof of coupling."
