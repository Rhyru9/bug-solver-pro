# PHP debugging

Official language/runtime documentation: [PHP manual](https://www.php.net/manual/en/). Match the executing version using the [documentation access workflow](../../framework-documentation.md).

Use for the PHP portion of the failing path. Start with [module selection](../index.md); apply the shared [stack-semantics workflow](../../14-stack-semantics.md) to versions or dependencies not covered here.

## Establish the executing stack

Inspect composer.json, composer.lock, PHP runtime/extensions, and web/queue worker startup configuration. Compare the failing process with the test process before interpreting different outcomes.

## Questions that change the investigation

- **Values and ownership:** Are array keys, null/missing values, numeric strings, or loose comparisons changing the branch? Where are references or serialized values reused?
- **Execution and lifecycle:** Is state scoped to a request or a long-running worker? When are transactions committed and jobs dispatched? Which errors reach the configured handler?
- **Discriminator:** Replay the boundary payload with its original types, then compare a fresh worker with repeated operations in one worker.

## Traps to rule out early

Check only rows that fit the symptom. Each is a candidate; confirm it on the executing version.

| Trap | Quick check |
|---|---|
| Loose `==` and non-strict `in_array` coerce values, so `"1e3" == "1000"` is true; some results changed in PHP 8 | Compare with `===` and `var_dump` both operands on the executing version |
| `empty("0")` is true | Submit `"0"` as a legitimate value |
| A `foreach` by reference leaves the variable bound to the last element | Inspect later loops that reuse the variable; `unset` it after the loop |
| `array_filter` keeps keys, so `json_encode` can produce an object instead of a list | Compare the wire output when a middle item is removed; `array_values` restores a list |
| Static and container state survives between jobs in long-running workers | Run A then B in one worker, then B in a fresh worker |
| Integer overflow becomes float | Check the type after arithmetic on large IDs or minor-unit amounts |
| `isset($a['k'])` is false when the key exists with `null` | Compare with `array_key_exists` |
| `strpos` returns `0` for a match at the start, which is falsy | Test a match at position 0; compare with `!== false` |
| `catch (Exception $e)` misses `Error`, including `TypeError` and `DivisionByZeroError` | Throw each in a test; use `Throwable` only where that is intended |
| `json_decode` returns `null` for invalid JSON unless `JSON_THROW_ON_ERROR` is set | Check `json_last_error()` for the failing body |
| `strlen` and `substr` count bytes and can cut a character | Test `é`; use `mb_*` for text |
| `DateTime::modify` changes the shared object; `DateTimeImmutable` returns a new one | Print both variables after the call |
| `clone` is shallow | Change a nested object in the clone and read the original |
| Float arithmetic before `floor` or an integer cast loses a unit | Evaluate `floor((0.1 + 0.7) * 10)`; keep money in minor units or a decimal type |
| The default file session is locked, so parallel requests from one user wait for each other | Time two requests in one session, then after `session_write_close()` |
| CLI, web and queue processes can load different `ini` files; OPcache can serve old code when timestamp checks are off | Compare the loaded `ini` and `opcache_get_status()` in the failing process type |
| cURL sets no total timeout; stream functions wait up to `default_socket_timeout`, 60 seconds by default | Call a listener that never answers, once per client |

## Commands that settle a question

Run them in the environment that fails, or an isolated copy. Dumps and traces can contain private data.

| Question | Command |
|---|---|
| Which configuration is loaded | `php --ini` for CLI; `php_ini_loaded_file()` inside the web process |
| Which version is installed, and why | `composer show <package>`, `composer why <package>` |
| Whether a file parses | `php -l <file>` |
| Hidden errors in an isolated run | `php -d display_errors=1 -d error_reporting=-1 <script>` |
| Where a value changes | Xdebug step debugging, or `debug_backtrace()` at the write |
| Which code OPcache holds | `opcache_get_status()` in the affected process type |

## Libraries

[Library traps](libraries.md): data access, queues and HTTP clients commonly used with this language.

## Framework modules

- [Symfony playbook](frameworks/symfony/playbook.md) · [boundary case](frameworks/symfony/boundary-case.md)
- [Laravel playbook](frameworks/laravel/playbook.md) · [boundary case](frameworks/laravel/boundary-case.md)

## Verify

Replay the original trigger, one healthy neighbor and the relevant error or cleanup path with the project's own runner, in the same build and worker mode as the failure.
