# C# / .NET debugging

Official language/runtime documentation: [C# guide](https://learn.microsoft.com/en-us/dotnet/csharp/). Match the executing version using the [documentation access workflow](../../framework-documentation.md).

Use for the C# / .NET portion of the failing path. Start with [module selection](../index.md); apply the shared [stack-semantics workflow](../../14-stack-semantics.md) to versions or dependencies not covered here.

## Establish the executing stack

Inspect project/solution files, global.json, resolved packages, target framework, and deployed runtime/configuration. Compare the failing process with the test process before interpreting different outcomes.

## Questions that change the investigation

- **Values and ownership:** Are nullability assumptions, value/reference copies, equality, decimal conversions, or deferred enumeration changing the result?
- **Execution and lifecycle:** Who awaits each Task and owns its cancellation token? Does a service or database context outlive its scope or run concurrently?
- **Discriminator:** Replay using the same target/runtime and provider; observe enumeration time, service scope, task completion, and disposal.

## Traps to rule out early

Check only rows that fit the symptom. Each is a candidate; confirm it on the executing version.

| Trap | Quick check |
|---|---|
| LINQ queries run when enumerated, possibly several times and against changed data | Count executions and compare with a materialized list |
| Exceptions from `async void` cannot be awaited by the caller | Search for `async void` outside event handlers |
| `.Result` and `.Wait()` block a thread; with a synchronization context they can deadlock | Inspect blocked threads and thread-pool growth under concurrency |
| `DbContext` does not support parallel operations | Look for unawaited queries or `Task.WhenAll` over one context |
| `DateTime` with `Kind=Unspecified` is converted by assumption | Log `Kind` at each conversion |
| `Math.Round` rounds midpoints to even by default | Test `2.5` against the business rounding rule |
| A missing JSON value for a non-nullable value type can become its default | Send the payload without the field and inspect the model |
| `FirstOrDefault` on value types returns `0` or another default that looks real | Check for an empty sequence explicitly |
| Integer arithmetic wraps unless `checked`; integer division truncates | Wrap the calculation in `checked` in the probe |
| Parsing and formatting use the current culture | Parse `1.5` under `de-DE`; pass `InvariantCulture` for data |
| `==` on values typed as `object` compares references | Compare with `Equals` and log the static types |
| Record equality compares contained collections by reference | Compare two records holding equal but separate lists |
| A `for` loop variable is shared by its lambdas; a `foreach` variable is not | Run the stored lambdas after the loop |
| Returning a task from a `using` block disposes the resource before the task ends | Change `return Work()` to `return await Work()` and compare |
| Awaiting `Task.WhenAll` throws only the first exception | Inspect the `Exception` of the combined task |
| `throw ex;` replaces the original stack trace | Search for it in rethrow paths; use `throw;` |
| `ConcurrentDictionary.GetOrAdd` can run its factory more than once | Count factory calls under a barrier |
| Static state is shared by all requests in a process and separate between instances | Interleave two users, then compare two processes |

## Commands that settle a question

Run them in the environment that fails, or an isolated copy. Dumps and traces can contain private data.

| Question | Command |
|---|---|
| Which package version is resolved | `dotnet list package --include-transitive` |
| Which SDK and runtime are used | `dotnet --info` |
| Thread-pool, GC and exception rates | `dotnet-counters monitor -p <pid>` |
| Where threads are waiting | `dotnet-stack report -p <pid>` |
| Where time goes | `dotnet-trace collect -p <pid>` |
| What stays in memory | `dotnet-gcdump collect -p <pid>`, twice |

## Libraries

[Library traps](libraries.md): data access, queues and HTTP clients commonly used with this language.

## Framework modules

- [ASP.NET Core playbook](frameworks/aspnet-core/playbook.md) · [boundary case](frameworks/aspnet-core/boundary-case.md)

## Verify

Replay the original trigger, one healthy neighbor and the relevant error or cleanup path with the project's own runner, in the same build and worker mode as the failure.
