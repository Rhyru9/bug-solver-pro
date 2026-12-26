#!/usr/bin/env bash
# Find symbol usages (functions, classes, fields, event names, route names, table/column names).
# Usage: scripts/find-usages.sh <symbol> [directory=.]
# Shows direct usages and possible indirect usages (strings/config/tests/migrations).
# Exit status: 0 complete, 1 usage error, 2 failed or incomplete search.
set -euo pipefail

SYMBOL="${1:-}"
DIR="${2:-.}"

if [ -z "$SYMBOL" ]; then
  echo "Usage: $0 <symbol> [directory]" >&2
  exit 1
fi

if [ ! -d "$DIR" ]; then
  echo "Search directory does not exist: $DIR" >&2
  exit 2
fi

# shellcheck source=_search-common.sh
HERE="${BASH_SOURCE[0]%/*}"
if [ "$HERE" = "${BASH_SOURCE[0]}" ]; then HERE=.; fi
. "$HERE/_search-common.sh"
TIMEOUT_CMD=""
INCOMPLETE=0

WORK_DIR=$(mktemp -d "${TMPDIR:-/tmp}/bug-solver-pro-usages.XXXXXX")
trap 'rm -rf "$WORK_DIR"' EXIT

# 1 means no match. 2 means some paths could not be read: keep what was found, but never call it complete.
capture_search() {
  local output="$1" status=0
  shift
  search_files "$@" > "$output" || status=$?
  case "$status" in
    0|1) ;;
    2) INCOMPLETE=1 ;;
    *) echo "Usage search failed (status $status); no reliable result is available." >&2; return 2 ;;
  esac
}

display_result() {
  if [ -s "$1" ]; then cut_lines "$1"
  elif [ "$INCOMPLETE" -eq 1 ]; then echo "(no match in readable files; the search is incomplete)"
  else echo "(none)"; fi
}

# Group by file path below the searched directory; line text and parent folders must not decide the group.
filter_result() {
  SEARCH_ROOT="$DIR" GROUP="$1" LC_ALL=C awk '{
    path = $0
    if (index(path, ENVIRON["SEARCH_ROOT"]) == 1) path = substr(path, length(ENVIRON["SEARCH_ROOT"]) + 1)
    sub(/:[0-9]+:.*/, "", path)
    if (tolower(path) ~ ENVIRON["GROUP"]) print
  }' "$WORK_DIR/all" > "$2"
}

echo "=== Direct usages: $SYMBOL ==="
capture_search "$WORK_DIR/direct" -F -w -e "$SYMBOL"
display_result "$WORK_DIR/direct"

# Naming variants may appear across layers. Leading underscores stay; HTTPServer splits into http_server.
name="${SYMBOL#"${SYMBOL%%[!_]*}"}"
prefix="${SYMBOL%"$name"}"
snake=$(printf '%s\n' "$name" | LC_ALL=C sed -E 's/([A-Z]+)([A-Z][a-z])/\1_\2/g; s/([a-z0-9])([A-Z])/\1_\2/g' | LC_ALL=C tr 'A-Z-' 'a-z_')
pascal=$(printf '%s\n' "$snake" | LC_ALL=C awk -F_ '{ for (i = 1; i <= NF; i++) out = out toupper(substr($i, 1, 1)) substr($i, 2); print out }')
camel=$(printf '%s\n' "$snake" | LC_ALL=C awk -F_ '{ out = $1; for (i = 2; i <= NF; i++) out = out toupper(substr($i, 1, 1)) substr($i, 2); print out }')
variants=("$snake" "$camel" "$pascal")
case "$snake" in
  *_*) variants+=("$(printf '%s\n' "$snake" | tr '_' '-')" "$(printf '%s\n' "$snake" | LC_ALL=C tr 'a-z' 'A-Z')") ;;
esac

seen=$'\n'"$SYMBOL"$'\n'
for variant in "${variants[@]}"; do
  variant="$prefix$variant"
  case "$seen" in *$'\n'"$variant"$'\n'*) continue ;; esac
  seen="$seen$variant"$'\n'
  echo
  echo "=== Naming variant: $variant ==="
  capture_search "$WORK_DIR/variant" -F -w -e "$variant"
  display_result "$WORK_DIR/variant"
done

capture_search "$WORK_DIR/all" -F -i -e "$SYMBOL"

echo
echo "=== Tests mentioning the symbol ==="
filter_result '(test|spec|__tests__|fixture)' "$WORK_DIR/tests"
display_result "$WORK_DIR/tests"

echo
echo "=== Migrations / seeders / configuration / documentation mentioning the symbol ==="
filter_result '(migrat|seed|config|\.ya?ml|\.json|\.md|openapi|swagger)' "$WORK_DIR/related"
display_result "$WORK_DIR/related"

# Names such as CredentialService.java are source files too, so a skip must be visible.
skipped=$(cd -- "$DIR" && find . \( -name node_modules -o -name .git -o -name vendor \) -prune -o \
  -type f \( -ipath '*secret*' -o -ipath '*credential*' \) -print 2>/dev/null | wc -l | tr -d ' ') || true

echo
echo "NOTE: indirect usages (reflection, dynamic strings, DI, raw queries, templates, external consumers)"
echo "may be missed, as may hidden folders (such as CI configuration), ignored files, and credential-like"
echo "names, which are skipped. Inspect access logs/metrics and consult consumer owners when contracts are involved."
if [ "${skipped:-0}" -gt 0 ]; then
  echo "Skipped $skipped file(s) whose path contains 'secret' or 'credential'. If any is source code, check it separately."
fi
if [ "$INCOMPLETE" -eq 1 ]; then
  echo "INCOMPLETE: some paths could not be read (see the errors above), so a missing usage is not evidence of no usage." >&2
  exit 2
fi
