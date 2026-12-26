# PHP: library traps

Read after the [language guide](guide.md) when a library, not the framework, owns the first incorrect boundary. These are hypotheses: check the installed version and configuration, then apply the [probe conditions](../../19-causal-decision-procedure.md).

| Library | Trap | Quick check | Contract |
|---|---|---|---|
| PDO | Before PHP 8.0 the default error mode was silent; the mode can still be changed per connection | Read `PDO::ATTR_ERRMODE` on the failing connection | [Docs](https://www.php.net/manual/en/pdo.error-handling.php) |
| Doctrine ORM | `DateTime` fields are compared by reference, so changing the object in place is not saved | Replace the object instead of modifying it and compare the SQL | [Docs](https://www.doctrine-project.org/projects/doctrine-orm/en/3.6/reference/basic-mapping.html) |
| Eloquent | Relations load lazily, one query per model, unless eager loaded | Enable `preventLazyLoading` in tests; count queries for 1 and 10 rows | [Docs](https://github.com/laravel/docs/blob/12.x/eloquent-relationships.md) |
| Guzzle | Both the total and the connect timeout default to waiting indefinitely | Call a listener that never answers | [Docs](https://docs.guzzlephp.org/en/stable/request-options.html) |

For a library not listed here, use [stack semantics](../../14-stack-semantics.md) and [adaptive research](../../13-research-adaptive.md). Shared mechanisms such as retries, pools and duplicate delivery are in [concurrency](../../06-concurrency-transactions.md).
