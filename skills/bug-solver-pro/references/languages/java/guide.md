# Java debugging

Official language/runtime documentation: [Java learning and API navigation](https://dev.java/learn/). Match the executing version using the [documentation access workflow](../../framework-documentation.md).

Use for the Java portion of the failing path. Start with [module selection](../index.md); apply the shared [stack-semantics workflow](../../14-stack-semantics.md) to versions or dependencies not covered here.

## Establish the executing stack

Inspect pom.xml or Gradle configuration, resolved dependencies, JDK, build artifact, and JVM launch options. Compare the failing process with the test process before interpreting different outcomes.

## Questions that change the investigation

- **Values and ownership:** Are boxed/null values, equality/hash behavior, decimal scale, or mutable keys involved? Which object owns shared state?
- **Execution and lifecycle:** Which executor/thread and transaction context execute the effect? Are futures observed and resources closed on error or cancellation?
- **Discriminator:** Use the executing artifact and matching JDK; record thread, object, connection, and transaction identity across the failing path.

## Traps to rule out early

Check only rows that fit the symptom. Each is a candidate; confirm it on the executing version.

| Trap | Quick check |
|---|---|
| `==` on boxed numbers compares references outside the guaranteed small-value cache | Test 127 and 128; use `equals` or unbox |
| `BigDecimal.equals` includes scale while `compareTo` does not; `new BigDecimal(0.1)` keeps float error | Compare `1.0` with `1.00` and trace how the value was constructed |
| Changing a field used by `hashCode` makes an entry unreachable in hash collections | Look the key up before and after the mutation |
| A failed `CompletableFuture` stays silent until something observes it | Attach a handler or join in the test and record the executing thread |
| `ThreadLocal` values survive in pooled threads | Reuse one worker for two identities; check removal in `finally` |
| `SimpleDateFormat` is not thread-safe | Share it across parallel parses, or check whether it is a static field |
| Unboxing a missing map value throws `NullPointerException` on a line without a visible dereference | Look for `int x = map.get(k)` and similar assignments |
| Integer arithmetic wraps silently, and integer division truncates | Use `Math.addExact` or `long` in the probe |
| Pattern `YYYY` is the week-based year, so late December can show the next year | Format December 31 of several years; use `yyyy` or `uuuu` |
| `LocalDateTime` has no zone | Find where the zone is assumed; compare `Instant` values |
| `toLowerCase()` and formatting depend on the default locale; before JDK 18 the default charset depended on the platform | Run with `-Duser.language=tr`, or pass the locale and charset explicitly |
| `Collections.unmodifiableList`, `subList` and `Arrays.asList` are views of other storage | Change the source and read the view |
| Arrays use reference equality | Compare with `Arrays.equals` |
| `return` in `finally` discards the exception | Throw a marker in `try` and see whether it escapes |
| A periodic executor task stops for good after one uncaught exception | Throw once and count later runs; inspect the returned future |
| `ExecutorService.submit` keeps the exception inside the `Future` | Call `get()` in the test, or compare with `execute` |
| Two versions of a class on the classpath cause `NoSuchMethodError` or old behavior | Print `Type.class.getProtectionDomain().getCodeSource()` |
| HTTP requests from `java.net.http` have no timeout unless one is set | Point the client at a listener that never answers |
| Static fields and singleton objects are shared by all requests in a JVM and separate between instances | Interleave two users in one process, then compare two processes |

## Commands that settle a question

Run them in the environment that fails, or an isolated copy. Dumps and traces can contain private data.

| Question | Command |
|---|---|
| Which version is resolved, and why | `mvn dependency:tree -Dincludes=<group>`, `gradle dependencyInsight --dependency <name>` |
| Who waits for whom | `jcmd <pid> Thread.print`, taken several times |
| What fills the heap | `jcmd <pid> GC.class_histogram` before and after the workload |
| Where time, locks and allocation go | `jcmd <pid> JFR.start duration=60s filename=<file>` |
| Where a class is loaded from | `java -Xlog:class+load ...` |
| Which JVM is running | `jcmd <pid> VM.version` |

## Libraries

[Library traps](libraries.md): data access, queues and HTTP clients commonly used with this language.

## Framework modules

- [Spring playbook](frameworks/spring/playbook.md) · [boundary case](frameworks/spring/boundary-case.md)

## Verify

Replay the original trigger, one healthy neighbor and the relevant error or cleanup path with the project's own runner, in the same build and worker mode as the failure.
