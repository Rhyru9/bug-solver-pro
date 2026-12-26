# C# / .NET: library traps

Read after the [language guide](guide.md) when a library, not the framework, owns the first incorrect boundary. These are hypotheses: check the installed version and configuration, then apply the [probe conditions](../../19-causal-decision-procedure.md).

| Library | Trap | Quick check | Contract |
|---|---|---|---|
| HttpClient | A client per call can exhaust ports; one long-lived client can keep an old DNS answer | Count sockets; check `PooledConnectionLifetime` | [Docs](https://learn.microsoft.com/en-us/dotnet/fundamentals/networking/http/httpclient-guidelines) |
| EF Core | `ExecuteUpdate` and `ExecuteDelete` run immediately and ignore the change tracker | Compare tracked entities with a fresh context after the call | [Docs](https://learn.microsoft.com/en-us/ef/core/saving/execute-insert-update-delete) |
| EF Core tests | A test double can accept what the real provider rejects | Run the failing query on the production provider | [Docs](https://learn.microsoft.com/en-us/ef/core/testing/choosing-a-testing-strategy) |
| System.Text.Json | Property matching is case-sensitive by default, while ASP.NET Core uses web defaults | Deserialize the same body with both option sets | [Docs](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/character-casing) |

For a library not listed here, use [stack semantics](../../14-stack-semantics.md) and [adaptive research](../../13-research-adaptive.md). Shared mechanisms such as retries, pools and duplicate delivery are in [concurrency](../../06-concurrency-transactions.md).
