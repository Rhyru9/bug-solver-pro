# JavaScript / TypeScript: library traps

Read after the [language guide](guide.md) when a library, not the framework, owns the first incorrect boundary. These are hypotheses: check the installed version and configuration, then apply the [probe conditions](../../19-causal-decision-procedure.md).

| Library | Trap | Quick check | Contract |
|---|---|---|---|
| Prisma | An `undefined` filter means "no condition", so an unset ID can match other rows | Log the `where` argument; call with the value missing | [Docs](https://www.prisma.io/docs/orm/prisma-client/special-fields-and-types/null-and-undefined) |
| Prisma | Every new `PrismaClient` opens its own pool; hot reload and per-request clients multiply connections | Count client instances and open connections | [Docs](https://www.prisma.io/docs/orm/prisma-client/setup-and-configuration/databases-connections) |
| BullMQ | A job whose worker cannot renew its lock, often because of blocking CPU work, is marked stalled and runs again | Listen for `stalled`; count executions per job ID | [Docs](https://docs.bullmq.io/guide/jobs/stalled) |
| KafkaJS | Offsets are committed automatically after the handler returns; work left detached is then lost on failure | Fail the detached work and check the committed offset | [Docs](https://kafka.js.org/docs/consuming) |
| Axios | The default timeout is 0, meaning none; status errors reject according to `validateStatus` | Call a listener that never answers; inspect the instance configuration | [Docs](https://github.com/axios/axios/blob/v1.x/README.md) |

For a library not listed here, use [stack semantics](../../14-stack-semantics.md) and [adaptive research](../../13-research-adaptive.md). Shared mechanisms such as retries, pools and duplicate delivery are in [concurrency](../../06-concurrency-transactions.md).
