# Changelog

## Unreleased

- Make two diagnostic hints safer: for a secret setting, report only whether it is set, never a redacted value; stop an instance only in an isolated environment.

## 1.3.0

- Protect the existing flow: record it before editing, fix inside it when possible, and ask the user before changing step order, adding a wait or lock in any component, or changing commit points, side effects, synchronous behavior, error handling or responses. `search.py --plan` repeats the reminder. The finish checklist and report template now cover it.

## 1.2.1

- Redesign the README: install command first, a signal-trace header, a workflow diagram, and collapsible install details. The images have light and dark versions and ship in the plugin ZIP.
- Check image and HTML link targets in the package check, and reject links that leave the standalone skill.
- `detect_stack.py`: fix quadratic patterns that could hang on a manifest with many blank lines; keep going past a locked subfolder or deeply nested JSON; recognize `axum.workspace = true`, `dev-requirements.txt`, `requirements/*.txt`, `gems.rb` and EF Core; ignore `// indirect` Go modules and Gradle block comments.
- `search.py`: rank candidates that cover the query above one rare matching word, so `--plan` no longer drops them; ignore contractions such as "doesn't"; match `cookies`, `cancelled` and `added` to their base words; accept spellings such as `Express.js`, `Vue 3` and `ASP.NET`; no longer crash on a console that cannot show a character.
- `find-usages.sh`: no longer abort on invalid UTF-8, or silently skip such files when `grep` is used; add PascalCase and UPPER_CASE variants, split `HTTPServer`, and drop repeated sections; shorten very long lines.
- `find-usages.sh` and `scan-risky-patterns.sh`: share one exclusion list for `rg` and `grep`; exclude credential-like names in any letter case and in folders; keep results when a file is unreadable, but report the search as incomplete with exit status 2.
- `co-change.sh` and `file-history.sh`: treat paths such as `app/[id]/page.tsx` literally, follow renames, and warn about shallow clones, whose oldest commit looked like coupling with every file. `file-history.sh` rejects an invalid count.
- Release ZIPs no longer include hidden files such as `.env` from a local checkout.

## 1.2.0

- Rewrite `SKILL.md` as six steps with a gate and one next reference each, a depth table, and routes for stalled investigations. It is about 40% shorter.
- Separate debugging guidance from maintenance: `references/coverage/`, `learned-cases.md`, `templates/stack-module.md` and the data schemas are now in `references/maintenance/`. One stack index, `references/languages/index.md`, replaces the two overlapping ones; `references/frameworks/index.md` is removed.
- Add 25 shared patterns, including wrong conditions, scheduled jobs, poison messages, clock skew, proxies, CORS, session cookies, query plans, schema locks, configuration precedence and dependency upgrades. The symptom table lists them for use without Python.
- Match common English inflections in search, so `retries` finds `retry`. Text output shows strong candidates in full and weaker ones by name. JSON fields are unchanged.
- Add `scripts/detect_stack.py` to list declared frameworks and the files to read.
- Add concrete traps with quick checks, and commands that settle common questions, to all eight language guides.
- Add `libraries.md` for each language: ORM, queue and HTTP client traps with official links.
- Add 47 framework recipes, two or three per framework, for a total of 135 indexed techniques. The coverage audit states which were executed.
- Replace two Nuxt documentation links that returned 404.
- Fix shell helpers: a path without history now fails instead of printing `(none)`; `co-change.sh` no longer counts the target as its own peer from a subfolder; `file-history.sh` no longer aborts on long histories; `find-usages.sh` groups by file path; `scan-risky-patterns.sh` says when a section is truncated.
- Include `CODE_OF_CONDUCT.md` and `SECURITY.md` in the plugin ZIP, where the README links to them.
- Extend package checks to file names in backticks, the catalog ID table, README counts and the required sections of each language guide.

## 1.1.0

- Add eight language groups and 22 framework/library modules with 66 debugging recipes, 22 deeper boundary cases, and direct official documentation maps.
- Make all 88 techniques searchable through per-language/framework data indexes. Add `--framework`, local source excerpts, and separate `framework_matches` output while preserving existing shared-result fields and flags.
- Expand the shared catalog from 48 to 54 heuristic patterns and exploration from 14 to 20 angles, covering data/query semantics, stale cache refills, lease fencing, retry multiplication, and probe validity.
- Add causal decision gates, composed-failure guidance, and tracked coverage/data audits with explicit evidence limits.
- Reject duplicate JSON keys, stale or cross-framework routes, and missing recipe indexes. Test retrieval, corruption handling, copied installations, and extracted ZIPs; add bounded SQL and optional FastAPI runtime probes.
- Rewrite the README around the investigation workflow, practical examples, installation, and upgrades. Bump the plugin version so existing marketplace installations can receive the new package.

## 1.0.1

- README install commands use the latest Skills CLI (`npx skills`). Pinning `@1.7.2` is documented as an option.
- User-facing install docs, after-install prompt, upgrade/remove, and compatibility notes for destination projects.
- Scan and usage helpers skip `.env` and credential-like names.
- Plugin description matches the skill's backend-or-application-logic scope.

## 1.0.0

- Installable Agent Skills package with a 48-pattern heuristic catalog, fourteen observation angles, and optional Python search (`--plan`, `--explore`).
- User README covers GitHub and local-clone install into a destination project, after-install prompt, upgrade, and remove. Skills CLI examples pin 1.7.2.
- `SKILL.md` routes catalog search to `17-structured-tooling.md`. Plugin and marketplace descriptions match the skill's backend-or-application-logic scope.
- Shell scan and usage search skip credential-like names (`.env`, `*.pem`, `secret`/`credential` paths) and fail when `timeout`/`gtimeout` is missing.
- CI validates package metadata, Markdown links, catalog schema, retrieval ranking, helper fixtures, and extracted ZIP behavior. Live install into every agent is outside that suite.
