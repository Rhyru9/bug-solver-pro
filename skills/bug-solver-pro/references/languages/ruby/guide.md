# Ruby debugging

Official language/runtime documentation: [Ruby documentation](https://www.ruby-lang.org/en/documentation/). Match the executing version using the [documentation access workflow](../../framework-documentation.md).

Use for the Ruby portion of the failing path. Start with [module selection](../index.md); apply the shared [stack-semantics workflow](../../14-stack-semantics.md) to versions or dependencies not covered here.

## Establish the executing stack

Inspect Gemfile, Gemfile.lock, Ruby implementation/version, and web/job worker startup configuration. Compare the failing process with the test process before interpreting different outcomes.

## Questions that change the investigation

- **Values and ownership:** Are mutable constants, shared class state, string/symbol keys, truthiness, or implicit conversions selecting the wrong path?
- **Execution and lifecycle:** When are lazy queries evaluated? Which callbacks and exceptions alter control flow? Is state isolated between reused workers and concurrent requests?
- **Discriminator:** Replay with matching worker mode and dependencies; compare fresh/reused objects and record query, callback, and commit order.

## Traps to rule out early

Check only rows that fit the symptom. Each is a candidate; confirm it on the executing version.

| Trap | Quick check |
|---|---|
| Only `nil` and `false` are falsy; `0` and `""` are truthy | Inspect the value with `p` before the condition |
| `Hash.new([])` returns the same array for every missing key | Compare `object_id` for two missing keys; use the block form |
| `:id` and `"id"` are different hash keys | Print `keys` at the boundary where data is parsed |
| `\|\|=` recomputes when the memoized value is `nil` or `false` | Count executions when the result is falsy |
| Class-level state survives between requests and is shared by threads | Run two identities through one process |
| `<<` and bang methods modify the shared object | Check `frozen?` and other holders of the reference |
| Integer division rounds toward negative infinity | Test `5 / 2` and `-5 / 2` on the actual operand types |
| A bare `rescue` catches `StandardError` only; `rescue Exception` also catches exits and signals | Raise the actual class in a test |
| An explicit `return` in `ensure` discards the exception | Raise a marker and see whether it escapes |
| An exception in a thread stays there until `join` or `value` | Join the thread in the probe |
| The interpreter lock does not make check-then-act or `+=` on shared state safe | Force a thread switch between read and write |
| `dup` and `clone` are shallow | Change a nested element and read the original |
| `1 == 1.0` is true, but they are different hash keys | Look up with both types |
| JSON turns symbols into strings | Print the parsed keys and values |
| `length` counts characters and `bytesize` counts bytes; joining incompatible encodings raises | Log `encoding` and `valid_encoding?` at the boundary |
| `Time.parse` without an offset uses the process time zone | Print `utc_offset` under two `TZ` values |
| Float arithmetic is inexact for money | Trace the first `to_f`; use `BigDecimal` or integer cents |
| `Net::HTTP` can retry idempotent requests by itself, and waits 60 seconds to open and to read by default | Check `max_retries` and count arrivals at a test server |
| Without `bundle exec`, another gem version can load | Print `Gem.loaded_specs['<gem>'].version` in the process |

## Commands that settle a question

Run them in the environment that fails, or an isolated copy. Dumps and traces can contain private data.

| Question | Command |
|---|---|
| Which gem version is resolved | `bundle info <gem>`; `bundle exec` for every command |
| Where a method is really defined | `obj.method(:name).source_location` and `.owner` |
| Where a value changes | `binding.irb`, or `TracePoint` in an isolated run |
| Hidden warnings | `ruby -w <script>` |
| Which test pollutes another | `bundle exec rspec --bisect --seed <seed>` |
| What stays in memory | `ObjectSpace.count_objects` before and after the workload |

## Libraries

[Library traps](libraries.md): data access, queues and HTTP clients commonly used with this language.

## Framework modules

- [Rails playbook](frameworks/rails/playbook.md) · [boundary case](frameworks/rails/boundary-case.md)

## Verify

Replay the original trigger, one healthy neighbor and the relevant error or cleanup path with the project's own runner, in the same build and worker mode as the failure.
