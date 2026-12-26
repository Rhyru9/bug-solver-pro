# Rust debugging

Official language/runtime documentation: [Rust documentation](https://doc.rust-lang.org/). Match the executing version using the [documentation access workflow](../../framework-documentation.md).

Use for the Rust portion of the failing path. Start with [module selection](../index.md); apply the shared [stack-semantics workflow](../../14-stack-semantics.md) to versions or dependencies not covered here.

## Establish the executing stack

Inspect Cargo.toml, Cargo.lock, toolchain, feature flags, target, and deployed binary. Compare the failing process with the test process before interpreting different outcomes.

## Questions that change the investigation

- **Values and ownership:** Do clone, shared ownership, interior mutation, numeric conversion, or serialization change the invariant? Does the issue cross an unsafe or FFI boundary?
- **Execution and lifecycle:** Which executor polls each future? Who observes task results and owns cancellation, locks, and cleanup across await points?
- **Discriminator:** Reproduce with matching features/profile; trace ownership and completion around the boundary, including drop and external effects.

## Traps to rule out early

Check only rows that fit the symptom. Each is a candidate; confirm it on the executing version.

| Trap | Quick check |
|---|---|
| Integer overflow panics in debug and wraps in release unless `overflow-checks` changes it | Run the boundary value in the deployed profile |
| `as` truncates between integer widths and saturates from float to integer | Replace with `try_into` in the probe and watch for the error |
| Dropping a future stops it at an await point, possibly after partial effects | Cancel at each await in the test and inspect state |
| Dropping a `JoinHandle` detaches the task and loses its error or panic | Await the handle in the probe |
| `let _ = lock()` releases immediately; `let _guard = lock()` holds until scope end | Check the binding name around the protected section |
| `.ok()`, `let _ = result` and `unwrap_or_default` hide errors | Surface the error at the first suspicious default |
| A blocking lock or call held across `.await` can stall the executor | Record holder and waiter while the task is suspended |
| `len` and slicing on `str` use bytes; slicing inside a character panics | Test `é`; use `chars()` or `get(..)` |
| `NaN` has no order, so `partial_cmp(..).unwrap()` in a sort panics | Include `NaN` in the test; consider `total_cmp` |
| `RefCell` checks borrows at runtime and panics on overlap | Find the borrow that is still alive across the call |
| A panic while holding a `Mutex` poisons it for later users | Look for the first panic, not the later `PoisonError` |
| A panic in a spawned thread does not stop the process | Join the handle and inspect the result |
| Iterator adapters are lazy; `map` without a consumer does nothing | Count calls of the closure |
| Dropping a `BufWriter` ignores flush errors, and `process::exit` skips destructors | Call `flush()` and check the result |
| `HashMap` iteration order is not stable | Sort before comparing or serializing |
| `SystemTime` can move backward; `Instant` is for elapsed time | Handle the `Err` from `duration_since` |
| Reference cycles of `Rc` or `Arc` are never freed | Log `strong_count` when the owner should be gone |
| A feature enabled by another workspace member changes this crate's behavior | Compare `cargo tree -e features` for both build commands |
| A `static` or shared `Arc` is per process; state built in a per-worker factory is per worker | Log the pointer identity and process ID with the value |

## Commands that settle a question

Run them in the environment that fails, or an isolated copy. Dumps and traces can contain private data.

| Question | Command |
|---|---|
| Which version is used, and by whom | `cargo tree -i <crate>` |
| Which features are active | `cargo tree -e features` |
| Where a panic starts | `RUST_BACKTRACE=1 <command>` |
| Behavior in the deployed profile | `cargo test --release` |
| Test interference | `cargo test -- --test-threads=1 --nocapture` |
| Undefined behavior in `unsafe` code | `cargo +nightly miri test` |
| What a macro generated | `cargo expand` (separate tool) |

## Libraries

[Library traps](libraries.md): data access, queues and HTTP clients commonly used with this language.

## Framework modules

- [Axum playbook](frameworks/axum/playbook.md) · [boundary case](frameworks/axum/boundary-case.md)
- [Actix Web playbook](frameworks/actix-web/playbook.md) · [boundary case](frameworks/actix-web/boundary-case.md)

## Verify

Replay the original trigger, one healthy neighbor and the relevant error or cleanup path with the project's own runner, in the same build and worker mode as the failure.
