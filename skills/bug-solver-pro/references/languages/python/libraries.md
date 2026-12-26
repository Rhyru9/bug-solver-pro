# Python: library traps

Read after the [language guide](guide.md) when a library, not the framework, owns the first incorrect boundary. These are hypotheses: check the installed version and configuration, then apply the [probe conditions](../../19-causal-decision-procedure.md).

| Library | Trap | Quick check | Contract |
|---|---|---|---|
| SQLAlchemy | Attributes expire at commit, so reading them after the session closes raises `DetachedInstanceError` | Read one attribute before and after commit and close | [Docs](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) |
| SQLAlchemy | A `Session` must not be shared by concurrent threads or tasks | Log session identity with thread or task identity | [Docs](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) |
| SQLAlchemy | A bulk update without session synchronization leaves loaded objects with old values | Compare the loaded object with a fresh session | [Docs](https://docs.sqlalchemy.org/en/20/orm/queryguide/dml.html) |
| Celery | A task can be redelivered or retried, so its effect can happen twice | Run the same task ID twice and count effects | [Docs](https://docs.celeryq.dev/en/stable/userguide/tasks.html) |
| Celery with Redis | A task still unacknowledged after the visibility timeout, 1 hour by default, is delivered to another worker; long countdowns count too | Compare task age with the configured timeout | [Docs](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html) |
| Requests | There is no timeout unless one is passed | Call a listener that never answers | [Docs](https://requests.readthedocs.io/en/latest/user/quickstart/) |

For a library not listed here, use [stack semantics](../../14-stack-semantics.md) and [adaptive research](../../13-research-adaptive.md). Shared mechanisms such as retries, pools and duplicate delivery are in [concurrency](../../06-concurrency-transactions.md).
