# Ruby: library traps

Read after the [language guide](guide.md) when a library, not the framework, owns the first incorrect boundary. These are hypotheses: check the installed version and configuration, then apply the [probe conditions](../../19-causal-decision-procedure.md).

| Library | Trap | Quick check | Contract |
|---|---|---|---|
| Sidekiq | Arguments are stored as JSON, so symbols, dates and objects do not survive | Print the arguments inside the job | [Docs](https://github.com/sidekiq/sidekiq/wiki/Best-Practices) |
| Active Job | A job enqueued inside a transaction can run before commit unless enqueueing is deferred | Hold the transaction open while a worker runs; check `enqueue_after_transaction_commit` | [Docs](https://guides.rubyonrails.org/active_job_basics.html) |
| Faraday | 4xx and 5xx responses raise only with the `RaiseError` middleware | Return 500 from a stub; inspect the middleware list | [Docs](https://github.com/lostisland/faraday/blob/main/docs/middleware/included/raising-errors.md) |

For a library not listed here, use [stack semantics](../../14-stack-semantics.md) and [adaptive research](../../13-research-adaptive.md). Shared mechanisms such as retries, pools and duplicate delivery are in [concurrency](../../06-concurrency-transactions.md).
