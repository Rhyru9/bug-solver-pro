# Shared by find-usages.sh and scan-risky-patterns.sh; source it, do not run it.
# One list for both tools and both search programs, so the exclusions cannot drift apart.

NOISE_DIRS=(.git node_modules vendor dist build .venv venv .ssh .aws)
NOISE_FILES=('*.lock' '*.min.*')
CREDENTIAL_NAMES=(.env '.env.*' '*.env' '*.pem' '*.p12' '*.pfx' '*.key' id_rsa 'id_rsa.*' id_ed25519 'id_ed25519.*'
  '*secret*' '*credential*' .netrc .npmrc .pypirc)

# grep has no case-insensitive exclusion: '*secret*' becomes '*[sS][eE]...*'.
any_case() {
  printf '%s\n' "$1" | LC_ALL=C awk '{
    out = ""
    for (i = 1; i <= length($0); i++) { c = substr($0, i, 1); out = out (c ~ /[a-z]/ ? "[" c toupper(c) "]" : c) }
    print out
  }'
}

# Sets SEARCH_CMD and REGEX_FLAG. rg already skips hidden and ignored files; grep is told to skip hidden ones.
if command -v rg >/dev/null 2>&1; then
  SEARCH_CMD=(rg --no-config --color=never --no-heading --with-filename -n)
  for name in "${NOISE_DIRS[@]}" "${NOISE_FILES[@]}"; do SEARCH_CMD+=(--glob "!$name"); done
  for name in "${CREDENTIAL_NAMES[@]}"; do SEARCH_CMD+=(--iglob "!$name"); done
  REGEX_FLAG=-e
else
  SEARCH_CMD=(grep -rnI '--exclude-dir=.[A-Za-z0-9_]*' '--exclude=.[A-Za-z0-9_]*')
  for name in "${NOISE_DIRS[@]}"; do SEARCH_CMD+=("--exclude-dir=$name"); done
  for name in "${NOISE_FILES[@]}"; do SEARCH_CMD+=("--exclude=$name"); done
  for name in "${CREDENTIAL_NAMES[@]}"; do
    pattern=$(any_case "$name")
    SEARCH_CMD+=("--exclude=$pattern" "--exclude-dir=$pattern")
  done
  REGEX_FLAG=-Ee
fi

# search_files <flags and pattern...>: search $DIR, with an optional time limit from $TIMEOUT_CMD.
# grep also applies its exclusions to the folder it is given, so run it from inside: a project
# called 'secret-santa' must not be skipped as a whole.
search_files() {
  if [ "${SEARCH_CMD[0]}" = rg ]; then
    ${TIMEOUT_CMD:+"$TIMEOUT_CMD" 30} "${SEARCH_CMD[@]}" "$@" -- "$DIR" </dev/null
  else
    # C locale: in a UTF-8 locale grep -I takes a Latin-1 source file for binary and skips it without a word.
    (export LC_ALL=C; cd -- "$DIR" && ${TIMEOUT_CMD:+"$TIMEOUT_CMD" 30} "${SEARCH_CMD[@]}" "$@" . </dev/null) \
      | SEARCH_ROOT="${DIR%/}" LC_ALL=C awk '{ print ENVIRON["SEARCH_ROOT"] substr($0, 2) }'
  fi
}

# A one-line bundle can be megabytes long; the location is what matters. C locale: invalid UTF-8 must not abort awk.
cut_lines() {
  LC_ALL=C awk '{ if (length($0) > 400) print substr($0, 1, 400) " ...[line cut]"; else print }' "$@"
}
