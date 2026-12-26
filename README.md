<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img src="assets/hero-light.svg" alt="bug-solver-pro. Find where it breaks. Prove why. Then fix it. A signal trace shows one webhook request, a lost reply, and a retry that sends the notification twice. The second notification is marked as the first wrong point." width="100%">
</picture>
</p>

[![Release](https://img.shields.io/github/v/release/Rhyru9/bug-solver-pro?color=0969DA)](https://github.com/Rhyru9/bug-solver-pro/releases/latest) [![Tests](https://github.com/Rhyru9/bug-solver-pro/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Rhyru9/bug-solver-pro/actions/workflows/tests.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-0969DA)](LICENSE)

A skill that teaches your coding agent to investigate a bug before it changes the code. It works in Claude Code, Codex and [other agents](COMPATIBILITY.md).

```bash
npx skills add Rhyru9/bug-solver-pro --skill bug-solver-pro
```

Then describe the failure and what should have happened:

> Replaying the same webhook sends another notification. Each event should notify once. Use bug-solver-pro to investigate, fix it, and verify retry behavior.

[How it works](#how-an-investigation-works) · [Supported stacks](#supported-stacks) · [Install options](#install-from-github) · [Search tools](#structured-diagnostic-tooling) · [Limits](#what-it-does-not-promise)

## How an investigation works

<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/workflow-dark.svg">
  <img src="assets/workflow-light.svg" alt="Six steps separated by gates: Define, Map, Prove, Impact, Fix, Verify. If a probe disagrees, go from Prove back to Map. If the original case still fails, go from Verify back to Prove." width="100%">
</picture>
</p>

Each step has a condition the agent must meet before it moves on. Here they are for the webhook in the first picture:

| Step | What the agent must show | In the webhook example |
|---|---|---|
| **Define** | How a correct result will be recognized | One event produces one notification |
| **Map** | The first point where something is wrong | The retry reaches the send step again |
| **Prove** | An experiment that could have disproved the cause | Lose the reply after sending, retry, count notifications |
| **Impact** | Everything that depends on the behavior | Other event types, queued retries, stored delivery records |
| **Fix** | Why the change prevents the cause, not only the symptom | Claim the event before sending, and handle a crash in between |
| **Verify** | The original case failing before and passing after | Replay, parallel delivery, and a crash between the two writes |

You get the cause, the change, what was tested, and what is still uncertain. If the bug cannot be reproduced, the agent works from the available evidence and says so.

Use it for wrong results, inconsistent state, races, failed integrations, slow or leaking code, and bugs that come back after a fix. It is not meant for planning new features.

## Supported stacks

| Language | Frameworks and libraries with local guidance |
|---|---|
| JavaScript / TypeScript | Express, NestJS, React, Next.js, Vue, Nuxt, Svelte, SvelteKit, Angular, Hono |
| Python | Django, FastAPI, Flask |
| PHP | Laravel, Symfony |
| Java | Spring |
| C# / .NET | ASP.NET Core, including EF Core boundary cases |
| Go | Gin, Echo |
| Rust | Axum, Actix Web |
| Ruby | Rails |

**What is inside**

- **135 techniques** for these 22 modules, each with a cause, a test that can rule it out, and a repair. Start at the [stack index](skills/bug-solver-pro/references/languages/index.md).
- **79 diagnostic patterns** that apply to any stack, such as duplicate delivery, stale caches and lost updates.
- **20 observation angles** for bugs that match nothing in the catalog.
- **A guide for each of the eight languages**, with common traps, diagnostic commands, and traps in popular ORM, queue and HTTP libraries.

Your stack is not listed? The workflow still applies. The agent then starts from how your code actually runs instead of borrowing rules from a similar framework.

<a id="install-from-github"></a>

## Install

**Any supported agent.** Run this in the project where you want the skill. It needs Node.js; `npx` fetches the [Skills CLI](https://github.com/vercel-labs/skills).

```bash
npx skills add Rhyru9/bug-solver-pro --skill bug-solver-pro            # this project
npx skills add Rhyru9/bug-solver-pro --skill bug-solver-pro --global   # all your projects
```

**Claude Code plugin.** Use this instead of the command above, not in addition to it.

```bash
claude plugin marketplace add Rhyru9/bug-solver-pro
claude plugin install bug-solver-pro@rhyru9-skills
```

| Installed with | Call it with |
|---|---|
| Skills CLI, in Claude Code | `/bug-solver-pro` |
| Skills CLI, in Codex | `$bug-solver-pro` |
| Claude Code plugin | `/bug-solver-pro:bug-solver-pro` |

<details>
<summary><strong>More install options and troubleshooting</strong></summary>

- <a id="install-for-multiple-agents"></a>**Choose agents without prompts:** add `--agent codex claude-code --yes`.
- **Copy files instead of linking them:** add `--copy`.
- **Install the plugin for one project:** add `--scope project` to `claude plugin install`.
- <a id="install-from-a-local-clone"></a>**Install from a local clone:** run `npx skills add /path/to/bug-solver-pro --skill bug-solver-pro` in the target project.
- <a id="verify-and-use"></a>**Check the installation:** run `npx skills list`, with `--global` for a user installation.
- **The agent does not see the skill:** follow the reload steps in [COMPATIBILITY.md](COMPATIBILITY.md), which also lists other agents and their folders.

Always install the complete skill folder; its guides, data and scripts refer to each other.

</details>

<details>
<summary><strong>Update or remove</strong></summary>

Skills CLI (add `--global` to remove a user installation):

```bash
npx skills update
npx skills remove bug-solver-pro
```

Claude Code plugin (restart Claude Code after updating):

```bash
claude plugin marketplace update rhyru9-skills
claude plugin update bug-solver-pro@rhyru9-skills
claude plugin uninstall bug-solver-pro@rhyru9-skills
```

Some reference files moved in 1.2.0. If you link to them, see [updating from 1.1.x](COMPATIBILITY.md#updating-from-11x).

</details>

<a id="structured-diagnostic-tooling"></a>

## Search tools

The agent can read the guides directly, so these scripts are optional. They run locally with Python 3.9 or later and need no packages.

```console
$ python3 "<skill-root>/scripts/search.py" "duplicate webhook retry"

## duplicate-delivery: Duplicate webhook or job effects [concurrency; heuristic]
Matched terms: duplicate, retry, webhook | Query coverage: 100% | Quality: matched
Experiment: In an isolated test replay one operation identity twice, including a lost
  acknowledgement after the first effect; inspect durable state and effect counts.
Falsifies: A reliable trace shows distinct legitimate operation identities or exactly
  one effect for the replayed identity at every relevant boundary.
```

The output above is shortened. `<skill-root>` is the installed folder that contains `SKILL.md`.

| Command | What it does |
|---|---|
| `detect_stack.py .` | Lists the frameworks a project declares and which guides to read |
| `search.py "<symptoms>"` | Finds matching patterns and framework techniques |
| `search.py "<symptoms>" --framework Express` | Limits techniques to one framework and prints its playbook |
| `search.py "<symptoms>" --plan` | Adds experiments to try |
| `search.py "<symptoms>" --explore` | Suggests other angles when nothing fits |

Describe the symptom in a few English words and leave out private data. Add `--json` for machine-readable output. The [tooling reference](skills/bug-solver-pro/references/17-structured-tooling.md) covers every option.

## What it does not promise

- **A search result is a lead, not a diagnosis.** Scores measure matching words. The agent still has to test the cause in your code.
- **Not every technique was run on real software.** Some rest on official documentation only. The [coverage audit](skills/bug-solver-pro/references/maintenance/gap-audit.md) says which, and the [data audit](skills/bug-solver-pro/references/maintenance/data-audit.md) lists the remaining gaps.
- **It has not been measured against other approaches.** The tests check the data, search and packaging, not how well an agent debugs.

<a id="skill-contents"></a>

## Contributing

Found a wrong result or a missing case? [Open an issue](https://github.com/Rhyru9/bug-solver-pro/issues). To add a technique, start from a real debugging gap and follow the [contributor guide](.github/CONTRIBUTING.md) and [module template](skills/bug-solver-pro/references/maintenance/stack-module-template.md).

| Path | Contents |
|---|---|
| [SKILL.md](skills/bug-solver-pro/SKILL.md) | The workflow the agent follows |
| [references/](skills/bug-solver-pro/references) | Shared reasoning, plus language and framework guides |
| [data/](skills/bug-solver-pro/data) | Searchable patterns and indexes |
| [CHANGELOG.md](CHANGELOG.md) | What changed in each version |

Please follow the [Code of Conduct](CODE_OF_CONDUCT.md). Report vulnerabilities privately through the [Security Policy](SECURITY.md).

[MIT](LICENSE) © 2026 Rhyru9
