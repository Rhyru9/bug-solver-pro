# 11. Symptoms → Possible Causes

Quick investigation prompts. Each row is a **hypothesis to test**, not a conclusion.

| Symptom | Possible causes | Quick check |
|---|---|---|
| Intermittent success/failure | Races, stale caches, async order, particular data, retries/duplicates, instance differences | Compare successful/failing requests (data, time, instance); repeat parallel runs |
| Works locally, fails in production | Config/env/flag differences, dependencies, legacy data, volume/concurrency, time zones, permissions | Compare config/versions; use authorized isolated fixtures/data copies |
| Appears after deployment | Code/migration/config changes, deployment order, old cache formats, rolling deployment | Compare healthy/failing deployments; inspect migration order |
| Duplicate data | Missing unique constraints, check-then-act, retries without idempotency, duplicate jobs/submissions | Find duplicates and associated request/job traces |
| Missing/invisible data | Soft-delete/tenant/status filters, rollback, lagging replicas, caches, silent job failures, unstable pagination | Compare primary sources and filters using test data/authorized access; inspect job logs |
| Incorrect numbers/totals | Double calculation, float/rounding, joins multiplying rows, units, operation order, legacy data | Calculate independently from raw data; inspect joins |
| Unexpected nulls | Optional fields, DTO/entity mapping, left joins, legacy data, serialization, missing defaults | Find where values first become null |
| Stuck statuses | Unvalidated transitions, uncompensated job failures, partial failures, lost events | Inspect status history and job logs |
| User A's data visible to user B | Missing tenant scope, cache keys lacking user/tenant, global/singleton state | Inspect queries/cache keys; reproduce with two tenants |
| Duplicate/missing email or notifications | Dispatch inside transactions, retries, duplicate listeners, rollback, inactive queues | Trace triggers and queue logs |
| Dates shift by a day / incorrect time | Time zones, DST, dates versus datetimes, parsing | Inspect UTC/local values across layers |
| Frontend fails after backend changes | Changed fields/types/error codes/order | Compare old/new responses |
| Tests pass but real bugs remain | Excessive mocks, unrealistic fixtures, untested failure paths | Test the relevant path without replacing the failing boundary with mocks |
| Flaky tests | Time, order, shared test state, races, residual data | Repeat, randomize order, isolate data |
| Sudden slowness | N+1, missing/unused indexes, locks, data growth, mass cache misses, retry storms | Inspect query plans and query counts |
| Memory keeps growing | Unbounded caches, retained listeners, leaked goroutines/promises, open connections | Profile heap; count connections/handles |
| DB deadlocks/timeouts | Inconsistent lock order, long transactions, bulk updates | Inspect wait/lock graphs, transaction scope, lock order |
| Fix A introduces bug B | Hidden coupling, incorrect diagnosis, conflicting rules | Follow `04-anti-fix-chain.md` |
| Fixed bug returns | Symptom-only fix, missed related bugs, branch drift, corrupted legacy data | Search related patterns; inspect data/branches |
| Different endpoints disagree | Duplicate logic, different filters/caches/data sources | Compare code paths and queries |
| Webhook/job executes twice | At-least-once delivery, retries, cron on multiple instances, missing dedupe | Inspect IDs/dedupe keys, schedules, instance counts |
| Wrong branch, discount or flag result | Inverted, mis-grouped or incomplete condition; coerced operand | Write the decision table; evaluate one input per row |
| Record saves or syncs repeatedly without end | Hook, webhook or sync triggering itself | Trace origin and value of each write after one update |
| Scheduled job runs several times, overlaps, or never runs | Undefined schedule owner, slow run, no live scheduler, schedule time zone | Log due time, instance, start and finish |
| Database rejects a valid-looking write | Missing parent, write order, legacy rows, reset sequence | Read the named constraint and the conflicting rows |
| Deleted or archived records reappear | Path bypasses a default filter; stale projection | Compare final SQL across list, count, join and export |
| Works in curl or Postman, blocked in the browser | Cross-origin policy, missing headers on error or redirect | Capture preflight and actual responses |
| Login succeeds, then the user is anonymous or loops | Cookie scope or attributes, session store not shared, redirect condition | Trace Set-Cookie, next Cookie header, session lookup |
| Valid token rejected on some servers | Clock offset, seconds versus milliseconds, wrong key | Compare issuer and verifier time and claims |
| 413, 502, 503 or 504 not seen by the application | Proxy size, timeout, health or routing rule | Match proxy and application logs by request identity |
| Connection reset after idle time | Pooled connection already closed by peer or firewall | Compare pool lifetime with every idle timeout |
| Queue stuck on one message | Permanent failure retried without a terminal outcome | Trace attempts and progress of the next message |
| Queue backlog keeps growing | Arrival exceeds completion, uneven partitions, retries | Measure arrival, completion and time per partition |
| Work lost during deploy or restart | Exit before accepted work completes or is requeued | In an isolated environment, stop an instance during one marked operation |
| Client stale after reconnect | Events lost between disconnect and resubscribe | Number events; reconnect and compare |
| One query slow without a code change | Changed plan, statistics, parameter value or type conversion | Compare actual plans and row estimates |
| Requests stall during a migration | Schema lock and queued statements | Inspect lock holders and waiters |
| Process killed or writes fail without an application error | Memory, disk, descriptor or container limit | Read exit reason and usage against the limit |
| Behavior changed after an upgrade | Changed default, error type, ordering or transitive dependency | Diff resolved versions; change one package |
| Setting has no effect | Precedence, naming, parsing, build-time value, missing restart | In the process, report the source and whether it matches the intended value; for a secret, only whether it is set |
| Values in the wrong column or parameter | Positional binding, header or delimiter drift | Send distinguishable marker values |
| Wrong sort order or failed equality | String versus number, collation, case, inconsistent comparator | Compare the failing pair in each layer |
| Quote or special character breaks an operation | Input concatenated into a query, command or template | Inspect the final statement and bound values |
| **No matching row** | Incomplete catalog | Map invariants/boundaries; discover semantics in `14`, experiments in `15`, research in `13` as needed |

## Usage

1. Choose matching rows; multiple matches are possible.
2. Turn proposed causes into hypotheses using `02-root-cause-analysis.md`.
3. Run discriminating checks; reject a prediction contradicted by sufficiently reliable observations. Missing/ambiguous evidence → INCONCLUSIVE, not automatically REJECTED.
4. Do not stop at the first plausible row.

## Catalog entries by domain

Each ID below has a mechanism, experiment, falsifier and limits in `data/patterns.json`. Without Python, search that file for `"id": "<id>"` and read the record.

| Domain | IDs |
|---|---|
| concurrency | `duplicate-delivery`, `check-then-act`, `commit-reply-ambiguity`, `commit-publish-gap`, `lost-update`, `deadlock-lock-order`, `out-of-order-write`, `write-skew`, `lease-fencing`, `scheduled-run-overlap` |
| state | `stale-projection`, `tenant-state-leak`, `legacy-data-shape`, `numeric-representation`, `partial-batch`, `durability-gap`, `stale-cache-refill`, `constraint-rejection`, `implicit-scope-omitted`, `duplicate-rule-drift` |
| contracts | `date-boundary`, `consumer-contract-drift`, `dependency-behavior-change`, `cross-origin-rejection` |
| performance | `resource-retention`, `query-amplification`, `pool-exhaustion`, `scheduler-starvation`, `algorithmic-growth`, `retry-amplification`, `consumer-lag`, `query-plan-change`, `schema-change-lock`, `host-resource-limit` |
| testing | `shared-test-state`, `incorrect-oracle`, `mocked-boundary-gap`, `uncontrolled-nondeterminism` |
| diagnosis | `deployment-mismatch`, `patch-chain`, `observer-effect`, `source-artifact-mapping`, `effective-configuration`, `lost-fix` |
| representation | `missing-empty-confusion`, `unicode-normalization`, `integer-overflow`, `query-cardinality`, `null-membership`, `comparison-semantics`, `positional-mapping` |
| lifecycle | `aliasing-mutation`, `use-after-release`, `session-state-reuse`, `initialization-order`, `cleanup-masks-failure`, `shutdown-interruption` |
| control-flow | `unawaited-work`, `swallowed-failure`, `invalid-state-transition`, `pagination-instability`, `off-by-one-boundary`, `nonterminating-progress`, `condition-mismatch`, `event-feedback-loop` |
| integration | `partial-stream-framing`, `truncated-write`, `external-retry-policy`, `native-abi-mismatch`, `clock-disagreement`, `poison-message`, `stale-connection-reuse`, `intermediary-limit`, `reconnect-gap` |
| security | `authorization-boundary`, `canonicalization-boundary`, `credential-scope-reuse`, `session-cookie-scope`, `input-interpreted-as-code` |
