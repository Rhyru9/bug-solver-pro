# Rust: library traps

Read after the [language guide](guide.md) when a library, not the framework, owns the first incorrect boundary. These are hypotheses: check the installed version and configuration, then apply the [probe conditions](../../19-causal-decision-procedure.md).

| Library | Trap | Quick check | Contract |
|---|---|---|---|
| SQLx | Dropping a transaction without `commit` rolls it back, including on an early `?` return | Return early in a test and read from another connection | [Docs](https://docs.rs/sqlx/latest/sqlx/struct.Transaction.html) |
| Reqwest | There is no total timeout by default | Call a listener that never answers | [Docs](https://docs.rs/reqwest/latest/reqwest/struct.ClientBuilder.html) |
| Reqwest | HTTP error statuses are ordinary responses until `error_for_status` is called | Return 500 from a stub | [Docs](https://docs.rs/reqwest/latest/reqwest/struct.Response.html) |
| Serde | Unknown fields are ignored for formats like JSON unless denied, so a misspelled optional field looks absent | Add `deny_unknown_fields` in the probe | [Docs](https://serde.rs/container-attrs.html) |
| Tokio | `select!` drops the losing branch; an operation that is not cancellation safe can lose data | Check the operation's cancel-safety note; count messages in and out | [Docs](https://docs.rs/tokio/latest/tokio/macro.select.html) |

For a library not listed here, use [stack semantics](../../14-stack-semantics.md) and [adaptive research](../../13-research-adaptive.md). Shared mechanisms such as retries, pools and duplicate delivery are in [concurrency](../../06-concurrency-transactions.md).
