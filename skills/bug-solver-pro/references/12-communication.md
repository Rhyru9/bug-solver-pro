# 12. Communication and Scope

## Clarification and authorization are different

Ask about correct behavior when requirements are ambiguous, business rules genuinely conflict, or fix options have different consequences that cannot be resolved from the repository/session. Provide findings, options, a recommendation, and the specific decision needed. Continue independent investigation that does not depend on the answer.

Use existing authorization. A fix request includes necessary investigation, local patches, checks, and reviewable migration/recovery designs. Contracts, money, authorization, or multiple modules require stronger analysis and evidence, not automatic reauthorization. The exception is a change to an existing flow, described below.

Production actions, real-data backfills, destructive operations, messaging, publishing, and deployment follow actual session/environment permissions. If new authorization is necessary, first complete available artifacts and checks; seek approval for a concrete action rather than an unprepared plan.

## Changing an existing flow

The flow is the path that cases outside the bug follow today, both when they succeed and when they fail, retry or are cancelled: the order of steps, commit points, side effects, what runs synchronously, and what callers receive. Other code, people and stored data may rely on it without any test saying so.

| Inside the flow: continue | Changes the flow: ask first |
|---|---|
| Correct a value, condition, query, mapping or type | Add, remove, merge or reorder steps in any component on the path, including a consumer |
| Make one step atomic with a conditional update, with the same result for working cases | Move a commit point or change what one transaction covers |
| Release a resource, or await work the flow already meant to await | Turn synchronous work into a job or event, or the reverse |
| Reject input or access that a documented rule already forbids | Add, drop, repeat or retime a side effect such as an email, payment or event |
| Correct handling of the failing case only | Change what an error does for other cases: commit instead of roll back, swallow, retry, or give up |
| Add a test or temporary instrumentation | Change responses, statuses or defaults that working callers receive |
| | Add a wait, retry, poll or lock, even a short one: it can block other work or hold it back when the awaited event never comes |
| | Change shared behavior outside the code: a dependency version, configuration default, schema constraint, isolation level, lock, timeout or cache lifetime |

**Find the hidden parts first.** Middleware, ORM hooks, database triggers, event listeners, scheduled jobs and configuration can add steps that the edited file does not show. Trace one real run where possible. A flow known only from reading is `[ASSUMED]`, so "unchanged" is then an assumption too.

When unsure, compare a working case and a failing one before and after the planned change. If either trace differs, apart from the bug itself, in a way a caller, consumer or operator could notice, treat it as a flow change.

Ask once, after the cause is supported and before editing the flow. Include:

1. **Current flow** and **proposed flow**, as short numbered steps with the difference marked.
2. **Why a fix inside the flow is not enough**, with the evidence. "Cleaner" is not a reason.
3. **Who is affected:** callers, consumers, stored data, messages already queued, and versions running together.
4. **Alternatives**, including the best fix inside the flow and what it leaves unsolved, then your recommendation.

Example:

> The event is published before the order is committed, so consumers sometimes read a missing order.
> Current: validate → publish → commit → respond. Proposed: validate → commit → **publish** → respond.
> Retrying in the consumer hides most cases but still fails when the commit rolls back. A crash between commit and publish would lose the event, which an outbox prevents at the cost of a new table and worker.
> Recommendation: the outbox. May I change the order this way, or do you prefer the simple reorder?

### Cases that are easy to misjudge

- **A recent change broke the flow.** Then the current flow is not the reference. Show the last good version and the commit that changed it. Restore it without asking only when history shows that the change was accidental and nothing depends on it yet; otherwise ask.
- **The user has uncommitted work in the same code.** Treat it as intended. Do not revert or rewrite it to restore an older flow.
- **The bug is an open access or data exposure.** Report it first, before other findings. Closing it according to a documented rule is inside the flow, but list who will lose access. If no rule says who should have access, ask.
- **The user's proposed fix changes the flow.** The request covers that change, not extra ones. If evidence shows it does not remove the cause, say so before applying it.
- **New evidence changes an approved plan.** Ask again when the flow to be built differs from the one approved.

### Approval

Do not ask again when the user already requested or approved that specific change. Approval for one change does not cover another. Without an answer, leave the flow as it is: finish the diagnosis, the reproduction and any valid fix inside the flow, label what remains unsolved, and deliver the flow change as a proposal.

## Scope

Repair the requested bug's mechanism. Related findings may be included when necessary for the invariant and within the task; report them. Keep independent findings, cosmetic refactoring, mass renaming, unnecessary upgrades, and architectural rewrites separate.

Templates are optional. Small bugs need brief notes/reports; long investigations benefit from ledgers preserving evidence and decisions. Do not ask users for information discoverable through code, tests, configuration, or history.

## Reporting

Lead with the result, then cause/evidence, changes, verification, and material limits/risks. Distinguish verified patches, candidate fixes, mitigation, data recovery, and deployment status. `[VERIFIED]` requires evidence context; `[ASSUMED]` is not evidence. When wrong, explain the updated understanding and correct it using new evidence.

Use relevant sections of `templates/final-report.md`; small fixes do not need the entire structure.
