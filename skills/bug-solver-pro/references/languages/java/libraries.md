# Java: library traps

Read after the [language guide](guide.md) when a library, not the framework, owns the first incorrect boundary. These are hypotheses: check the installed version and configuration, then apply the [probe conditions](../../19-causal-decision-procedure.md).

| Library | Trap | Quick check | Contract |
|---|---|---|---|
| Kafka consumer | Processing longer than `max.poll.interval.ms` removes the consumer from its group, and its records are delivered again | Compare batch processing time with the setting; log rebalances | [Docs](https://kafka.apache.org/39/generated/consumer_config.html) |
| Jackson | Unknown properties fail by default, but frameworks may change the mapper | Inspect the mapper instance that is actually used | [Docs](https://github.com/FasterXML/jackson-databind/wiki/Deserialization-Features) |
| Spring Boot with JPA | Open EntityManager in View is on by default for web requests, hiding lazy loading that fails in jobs | Run the same code outside a request; check `spring.jpa.open-in-view` | [Docs](https://docs.spring.io/spring-boot/reference/data/sql.html) |
| HikariCP | A connection not returned on some path drains the pool | Set `leakDetectionThreshold` in isolation and read the reported stack | [Docs](https://github.com/brettwooldridge/HikariCP) |

For a library not listed here, use [stack semantics](../../14-stack-semantics.md) and [adaptive research](../../13-research-adaptive.md). Shared mechanisms such as retries, pools and duplicate delivery are in [concurrency](../../06-concurrency-transactions.md).
