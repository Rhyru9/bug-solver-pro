#!/usr/bin/env bash
# List candidate LOCATIONS for manual inspection during bug investigation.
# This is a simple text search, not proof of bugs; it can miss cases (false negatives) or be noisy (false positives).
# Patterns spanning multiple lines are not detected.
# Usage: scripts/scan-risky-patterns.sh [directory=.]
# Exit status: 0 complete, 2 failed or incomplete search.
set -euo pipefail

DIR="${1:-.}"
MAX=30

if [ ! -d "$DIR" ]; then
  echo "Search directory does not exist: $DIR" >&2
  exit 2
fi

if command -v timeout >/dev/null 2>&1; then
  TIMEOUT_CMD=timeout
elif command -v gtimeout >/dev/null 2>&1; then
  TIMEOUT_CMD=gtimeout
else
  echo "This optional helper requires timeout or gtimeout. Use IDE search or scripts/search.py for catalog guidance instead." >&2
  exit 2
fi

# shellcheck source=_search-common.sh
HERE="${BASH_SOURCE[0]%/*}"
if [ "$HERE" = "${BASH_SOURCE[0]}" ]; then HERE=.; fi
. "$HERE/_search-common.sh"
INCOMPLETE=0

search() {
  # $1 = regex pattern (ERE). Output: file:line:text
  search_files "$REGEX_FLAG" "$1"
}

section() {
  local title="$1" pattern="$2" out status=0 line count=0
  echo
  echo "=== $title ==="
  out=$(search "$pattern" | cut_lines | awk -v maximum="$((MAX + 1))" 'NR <= maximum') || status=$?
  case "$status" in
    0|1) ;;
    # Some paths could not be read: keep the matches and the other sections, but never call it complete.
    2) INCOMPLETE=1 ;;
    *) echo "Search failed for '$title' (status $status); empty output is not evidence of no matches." >&2; return 2 ;;
  esac
  if [ -z "$out" ]; then
    if [ "$status" -eq 2 ]; then echo "(no match in readable files; the search is incomplete)"; else echo "(none)"; fi
    return 0
  fi
  while IFS= read -r line; do
    count=$((count + 1))
    if [ "$count" -gt "$MAX" ]; then
      echo "(showing the first $MAX; more matches exist, so narrow the directory)"
      break
    fi
    printf '%s\n' "$line"
  done <<< "$out"
}

section "Empty single-line catch/except blocks (swallowed errors)" \
  'catch\s*(\([^)]*\))?\s*\{\s*\}|except[^:]*:\s*pass'

section "Patch markers (TODO/FIXME/HACK/workaround)" \
  'TODO|FIXME|HACK|XXX|workaround|temporary fix|quick fix'

section "Delay/sleep (using delays to 'solve' races is not a fix)" \
  'sleep\(|time\.Sleep|Thread\.sleep|usleep\(|setTimeout\('

section "forEach(async ...) (iterations are not awaited)" \
  'forEach\(\s*(async|\w+\s*=>\s*\{?\s*await)'

section "Transaction locations (inspect external effects inside them: email, HTTP, job dispatch)" \
  'transaction\(|@Transactional|\.begin\(|BEGIN;|atomic\('

section "Cache writes (inspect invalidation across write paths and TTLs)" \
  'cache\.(set|put)|Cache::(put|remember|forever)|redis\.(set|setex)|\.setex\('

section "Raw queries (bypassing ORM soft-delete/tenant scopes)" \
  'DB::raw|DB::select|executeRaw|queryRaw|\.raw\(|\.execute\(\s*f?["'"'"']'

section "Disabled safeguards (skipped tests, ignored lint/types)" \
  '\.skip\(|\bxit\(|@Ignore|pytest\.mark\.skip|eslint-disable|@ts-ignore|@ts-nocheck|# noqa|nolint'

echo
echo "Done. Each line is only a candidate; inspect context before drawing conclusions."
if [ "$INCOMPLETE" -eq 1 ]; then
  echo "INCOMPLETE: some paths could not be read (see the errors above)." >&2
  exit 2
fi
