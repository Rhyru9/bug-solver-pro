# Go: library traps

Read after the [language guide](guide.md) when a library, not the framework, owns the first incorrect boundary. These are hypotheses: check the installed version and configuration, then apply the [probe conditions](../../19-causal-decision-procedure.md).

| Library | Trap | Quick check | Contract |
|---|---|---|---|
| database/sql | The number of open connections is unlimited by default | Read `DB.Stats()` under load | [Docs](https://pkg.go.dev/database/sql) |
| database/sql | An error during iteration only appears in `rows.Err()` | Cancel the context mid-iteration and check it after the loop | [Docs](https://pkg.go.dev/database/sql) |
| GORM | `Updates` with a struct skips zero values, so `false`, `0` and `""` are not saved | Read the generated SQL; use a map or `Select` | [Docs](https://gorm.io/docs/update.html) |
| GORM | `First`, `Last` and `Take` return `ErrRecordNotFound`; other finders do not | Query a missing row through the actual method | [Docs](https://gorm.io/docs/error_handling.html) |
| net/http client | The caller must close the response body | Count open connections over repeated calls and on error paths | [Docs](https://pkg.go.dev/net/http) |

For a library not listed here, use [stack semantics](../../14-stack-semantics.md) and [adaptive research](../../13-research-adaptive.md). Shared mechanisms such as retries, pools and duplicate delivery are in [concurrency](../../06-concurrency-transactions.md).
