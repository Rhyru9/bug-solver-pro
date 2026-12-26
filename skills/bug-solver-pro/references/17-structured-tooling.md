# 17. Using the diagnostic tools

Use when a symptom is unclear and you want candidate mechanisms or the right playbook. Schemas and validation rules for maintainers are in [data contracts](maintenance/data-contracts.md).

Run scripts by their installed absolute path, from any directory. They need Python 3.9+, use no network and write nothing.

## Which command

| You have | Command |
|---|---|
| A project, stack not yet clear | `detect_stack.py <project>` |
| A symptom | `search.py "<symptom>" --plan` |
| A symptom and a known framework | `search.py "<symptom>" --framework "<name>" --plan` |
| No useful match | `search.py "<symptom>" --explore` |

Add `--json` for structured output, `--domain <name>` to filter strictly, and `-n <1-10>` to change the number of results.

Domains: `concurrency`, `state`, `contracts`, `performance`, `testing`, `diagnosis`, `representation`, `lifecycle`, `control-flow`, `integration`, `security`. Omit the filter when the boundary is uncertain; filtering never falls back to other domains.

## Writing a query

Use 2–5 English words for what is observed: `duplicate webhook retry`, not `the webhook bug`. Leave out names, IDs and secrets. Common inflections are matched (`retries`, `retried`, `retry`), but synonyms are not understood, so try another word for the same symptom when the first query is weak.

## Reading `search.py` output

| Field | Meaning | What to do |
|---|---|---|
| `matched` | More than half of at least two meaningful words matched | Treat as a hypothesis; check its limits, then run its experiment |
| `weak_match` | One word, or at most half of them, matched | A lead only; never promoted into plan hypotheses |
| `no_match` | No word matched | Rephrase once, then use `--explore`. This does not mean the bug is unusual |
| `framework_matches` | Separate search over framework recipes, with its own status | Confirm that the application uses that framework before applying a recipe |
| `unmatched_terms` | Words the catalog does not contain | Consider a different word |

Text output shows strong candidates in full and lists weaker ones by name. JSON keeps every field for each result.

`--plan` adds context to establish, hypotheses marked `ASSUMED`, and a next step. `--explore` prints observation questions and never proposes hypotheses. `--framework` adds the full local playbook and boundary case; it does not detect the stack or change the shared ranking. An unknown framework, invalid query or damaged data exits with status 2 and no partial output.

## Reading `detect_stack.py` output

It lists frameworks **declared** in manifests, up to four folders deep, and the bundled files for each. It does not establish the installed version, the running process, or which framework owns the bug. A manifest it cannot read is reported as unknown rather than treated as empty.

## Limits

Scores are word overlap, not causal confidence. Entries are heuristics curated from this skill's references, not verified incidents. Tests cover tool behavior and retrieval, not whether an agent diagnoses a real bug correctly. Known gaps are tracked in the [gap audit](maintenance/gap-audit.md).
