# Python debugging

Official language/runtime documentation: [Python language and standard library](https://docs.python.org/3/). Match the executing version using the [documentation access workflow](../../framework-documentation.md).

Use for the Python portion of the failing path. Start with [module selection](../index.md); apply the shared [stack-semantics workflow](../../14-stack-semantics.md) to versions or dependencies not covered here.

## Establish the executing stack

Inspect pyproject.toml or requirements files, lockfiles, interpreter/virtual environment, and worker launch configuration. Compare the failing process with the test process before interpreting different outcomes.

## Questions that change the investigation

- **Values and ownership:** Do mutable defaults, shared class attributes, aliases, or late-bound closures retain state between calls? Is a returned iterator consumed?
- **Execution and lifecycle:** Which calls block the executing worker? Which coroutine/task is actually awaited, cancelled, or observed? Where is a session acquired and released?
- **Discriminator:** Run the failing input in the same interpreter and worker mode; compare fresh versus reused state and record task/session ownership.

## Traps to rule out early

Check only rows that fit the symptom. Each is a candidate; confirm it on the executing version.

| Trap | Quick check |
|---|---|
| Mutable default arguments are created once, when the function is defined | Call twice without the argument and compare `id()` and content |
| Closures in a loop read the variable's final value | Print the captured value when the callback runs, not when it is created |
| Iterators and generators are consumed once | Check whether logging, `list()` or a second loop already consumed it |
| `if value:` treats `0`, `""` and empty collections as missing | Log `repr(value)`; use `is None` when only absence matters |
| `Decimal(0.1)` keeps the binary float error; `round()` rounds halves to even | Trace the first float conversion and test an exact `.5` boundary |
| Ordering a naive against an aware datetime raises; `timestamp()` treats naive values as local time | Log `tzinfo` at each boundary |
| A blocking call inside `async def` stalls every task on that event loop | Enable asyncio debug mode and look for slow-callback reports |
| The loop keeps only a weak reference to tasks, and an unobserved task hides its exception | Keep a reference, await it, or attach a done callback that reads the result |
| `[[]] * n` repeats one inner list; `copy.copy` is shallow | Change one element and print all of them |
| A mutable class attribute is shared by every instance | Compare `id(a.items)` and `id(b.items)` |
| Removing items from a list while iterating skips elements | Run the loop on `[1, 2, 3, 4]` and count visits |
| `is` tests identity, not equality | Replace with `==` except for `None` and sentinels |
| `True`, `1` and `1.0` are the same dictionary key | Print the keys after inserting each |
| `return` in `finally` discards the active exception | Raise a marker in `try` and see whether it escapes |
| `except Exception` does not catch `asyncio.CancelledError`; catching it without re-raising blocks cancellation | Cancel the task in a test and check cleanup and final state |
| `json.dumps` turns integer keys into strings and tuples into lists, and rejects dates and `Decimal` | Round-trip the actual value and compare types |
| Adding a `timedelta` to a zoned datetime uses wall-clock time across DST | Compare the difference after converting both values to UTC |
| `open()` without `encoding` can use the platform encoding | Print the file object's `encoding` in both environments |
| Module globals are separate in every worker process | Log `os.getpid()` with the value |
| A local file can shadow a library, and an import cycle exposes a partly initialized module | Print `module.__file__`; read the first import in the traceback |

## Commands that settle a question

Run them in the environment that fails, or an isolated copy. Dumps and traces can contain private data.

| Question | Command |
|---|---|
| Which file and version are loaded | `python -c "import pkg; print(pkg.__file__)"`, `python -m pip show <package>` |
| Hidden warnings, unclosed resources, slow callbacks | `python -X dev <script>` |
| Where a hung process is waiting | `python -X faulthandler`, with `faulthandler.dump_traceback_later(<seconds>)` |
| Where state first becomes wrong | `python -m pdb <script>` or `breakpoint()` |
| Where time goes | `python -m cProfile -s cumtime <script>` |
| What keeps allocating | `tracemalloc` snapshots before and after the workload |
| Why startup or import is slow | `python -X importtime -c "import pkg"` |

## Libraries

[Library traps](libraries.md): data access, queues and HTTP clients commonly used with this language.

## Framework modules

- [Django playbook](frameworks/django/playbook.md) · [boundary case](frameworks/django/boundary-case.md)
- [FastAPI playbook](frameworks/fastapi/playbook.md) · [boundary case](frameworks/fastapi/boundary-case.md)
- [Flask playbook](frameworks/flask/playbook.md) · [boundary case](frameworks/flask/boundary-case.md)

## Verify

Replay the original trigger, one healthy neighbor and the relevant error or cleanup path with the project's own runner, in the same build and worker mode as the failure.
