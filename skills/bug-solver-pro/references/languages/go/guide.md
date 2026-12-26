# Go debugging

Official language/runtime documentation: [Go documentation](https://go.dev/doc/). Match the executing version using the [documentation access workflow](../../framework-documentation.md).

Use for the Go portion of the failing path. Start with [module selection](../index.md); apply the shared [stack-semantics workflow](../../14-stack-semantics.md) to versions or dependencies not covered here.

## Establish the executing stack

Inspect go.mod, go.sum, toolchain/build flags, executable, and service launch environment. Compare the failing process with the test process before interpreting different outcomes.

## Questions that change the investigation

- **Values and ownership:** Are interface values hiding nil, slices sharing storage, map entries missing, or value copies sharing pointers? Where is state owned?
- **Execution and lifecycle:** Which goroutine closes each channel and observes each error? Do cancellation and return release goroutines, response bodies, rows, and locks?
- **Discriminator:** Minimize the failing operation and track goroutine/resource ownership; use the project's race-enabled checks when shared-memory evidence warrants them.

## Traps to rule out early

Check only rows that fit the symptom. Each is a candidate; confirm it on the executing version.

| Trap | Quick check |
|---|---|
| An interface holding a typed nil pointer is not equal to `nil` | Print `%T` and `%v`; return a literal `nil` error |
| `append` can write into an array shared with another slice | Log `len` and `cap`, then modify one slice and read the other |
| Loop variables are shared across iterations when `go.mod` declares a version before 1.22 | Check the `go` directive before suspecting captured variables |
| `:=` in an inner scope shadows the outer `err` or result | Inspect the assignment on the failing branch or run a shadow analyzer |
| An unclosed response body or rows object holds its connection | Count open connections on success, early return and error |
| Missing JSON fields become zero values; unexported fields are ignored | Decode a payload without the field; use a pointer when absence matters |
| `defer` in a loop runs when the function returns, not per iteration | Track open handles during the loop |
| Unsynchronized map access can crash; the race detector sees only code that runs | Execute the suspected overlap under `-race` |
| Fixed-size integers wrap silently; integer division truncates | Print the value before the narrowing or the operation |
| Decoding a JSON number into `any` gives `float64`, which loses large integers | Decode into a typed field or use `Decoder.UseNumber` |
| `len` and indexing on a string count bytes | Test `é`; compare with `[]rune(s)` |
| `==` on `time.Time` also compares location and monotonic clock | Compare with `Equal`; round-trip the value through storage |
| `err == target` fails for wrapped errors | Use `errors.Is` or `errors.As` |
| A nil slice encodes as `null`, an empty slice as `[]` | Compare the encoded bytes |
| The `range` value is a copy, so changes to it are lost | Assign through the index and compare |
| Writing to a nil map panics | Check every constructor path |
| Arguments of a deferred call are evaluated at the `defer` statement | Defer a closure and compare the logged value |
| A panic is recoverable only in its own goroutine; otherwise it ends the process | Panic inside the spawned goroutine in a test |
| A goroutine blocked on a channel nobody reads never ends | Compare `runtime.NumGoroutine()` before and after the operation |
| `http.DefaultClient` has no timeout | Call a listener that never answers |
| Package-level variables are shared by concurrent handlers and separate in each instance | Overlap two requests under `-race`; then compare two processes |

## Commands that settle a question

Run them in the environment that fails, or an isolated copy. Dumps and traces can contain private data.

| Question | Command |
|---|---|
| Which version is resolved, and why | `go list -m <module>`, `go mod why -m <module>` |
| What a deployed binary was built from | `go version -m <binary>` |
| Suspicious copies of locks, bad formats, lost cancels | `go vet ./...` |
| Data races on executed paths | `go test -race -count=1 -run <Test> ./...` |
| Where goroutines wait | Send `SIGQUIT` to an isolated process, or read the `goroutine` profile with `go tool pprof` |
| CPU and memory cost | `go test -bench <Name> -cpuprofile cpu.out -memprofile mem.out` |

## Libraries

[Library traps](libraries.md): data access, queues and HTTP clients commonly used with this language.

## Framework modules

- [Echo playbook](frameworks/echo/playbook.md) · [boundary case](frameworks/echo/boundary-case.md)
- [Gin playbook](frameworks/gin/playbook.md) · [boundary case](frameworks/gin/boundary-case.md)

## Verify

Replay the original trigger, one healthy neighbor and the relevant error or cleanup path with the project's own runner, in the same build and worker mode as the failure.
