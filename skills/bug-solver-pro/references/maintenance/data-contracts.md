# Data contracts for maintainers

For changing this skill's data, not for debugging a project. Usage is in [diagnostic tools](../17-structured-tooling.md).

## Ownership

| Layer | Resource | Owns |
|---|---|---|
| Workflow | `SKILL.md` | Steps, gates and routing |
| Shared catalog | `data/patterns.json` | Mechanisms with experiments and falsifiers |
| Exploration | `data/angles.json` | Questions independent of catalog fit |
| Framework recipes | `references/languages/<language>/frameworks/<framework>/*.md` | Mechanism, probe, repair and contracts |
| Recipe index | `data/frameworks/<language>/<framework>/recipes.json` | IDs, domains, keywords and headings; never a copy of recipe text |
| Ranking and validation | `scripts/core.py`, `scripts/recipe_index.py`, `scripts/frameworks.py` | Schema checks, word normalization, BM25 ranking, module lookup |
| Stack detection | `scripts/detect_stack.py` | One rule per bundled framework module |

`scripts/validate_data.py` checks the installed data. Repository checks and tests are described in the [contributor guide](https://github.com/Rhyru9/bug-solver-pro/blob/main/.github/CONTRIBUTING.md).

## Shared catalog

Schema version 1 has a `patterns` array. Every record contains exactly these fields:

| Field | Meaning |
|---|---|
| `id`, `domain`, `title` | Stable identity, one of the eleven domains, readable name |
| `signals`, `keywords` | Observable symptoms and English aliases |
| `mechanism` | Candidate failure mechanism |
| `experiment` | Safe, isolated discriminator |
| `falsifies` | Observation that contradicts the candidate |
| `verification` | Checks after the fix |
| `limits` | Applicability limits and competing explanations |
| `references` | Local guidance; **the first entry is shown as the one to read first** |
| `evidence_kind` | Always `heuristic` |

Add a pattern only for a distinct mechanism. If an existing record already owns the symptom, add keywords there. List every new ID in the catalog table of [symptoms](../11-symptom-to-cause.md); the package check enforces this.

## Exploration angles

Schema version 1 has an `axes` array with `id`, `domains`, `trigger`, `question`, `observation` and `references`. All eleven domains must be routed. Angles are questions, not incidents or a closed taxonomy.

## Framework recipe indexes

Schema version 1 has `language`, `framework` and a nonempty `recipes` list. Each recipe has `id`, `domain`, `keywords`, `references`, `heading` and `evidence_kind`.

- IDs are globally unique, lowercase and hyphenated. Do not reuse an ID for another mechanism.
- `references` holds one `playbook.md` or `boundary-case.md` owned by the same framework.
- `heading` is the exact Markdown heading, including its prefix and number. Headings inside code fences are ignored.
- Every numbered playbook recipe and boundary case is indexed exactly once.
- Metadata must match the folder path, and every module needs an index and a detection rule.

Loading rejects duplicate JSON keys. Validation finds structural drift; it does not judge semantic truth, URL availability or effectiveness.

## Ranking rules

Queries and documents are lowercased, stop words are removed, and common English inflections are folded. The same term statistics are used before and after filtering. One meaningful term, or at most 50% coverage, is weak. Results above that are listed first, then rows are ordered by score. Weak results never become plan hypotheses. When changing the rules or keywords, run `tests/test_retrieval_quality.py`, which includes unrelated queries that must not match.
