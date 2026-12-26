# JavaScript / TypeScript debugging

Official language/runtime documentation: [Node.js runtime API](https://nodejs.org/api/); [TypeScript compiler and language](https://www.typescriptlang.org/docs/). Match the executing version using the [documentation access workflow](../../framework-documentation.md).

Use for the JavaScript / TypeScript portion of the failing path. Start with [module selection](../index.md); apply the shared [stack-semantics workflow](../../14-stack-semantics.md) to versions or dependencies not covered here.

## Establish the executing stack

Inspect package.json, the active lockfile, tsconfig files, runtime launch flags, and emitted JavaScript/source maps. Compare the failing process with the test process before interpreting different outcomes.

## Questions that change the investigation

- **Values and ownership:** Is the failure in source or emitted code? Are values coerced, missing, null, or precision-sensitive? Which objects are shared across requests?
- **Execution and lifecycle:** Which promises are awaited or detached? Where are rejections observed? Does cancellation stop the work or only the caller?
- **Discriminator:** Replay the same input through the built entrypoint; capture value types and a task timeline around the first incorrect boundary.

## Traps to rule out early

Check only rows that fit the symptom. Each is a candidate; confirm it on the executing version.

| Trap | Quick check |
|---|---|
| `value \|\| fallback` also replaces `0`, `""` and `false` | Log the raw value and type before the expression; `??` replaces only null and undefined |
| `array.sort()` compares as strings by default and changes the array in place | Sort `[10, 9, 1]` through the same call; check who else holds the array |
| `forEach(async ...)` is not awaited; `Promise.all` rejects on the first failure while the others continue | Record start and finish of each task relative to the caller's return |
| TypeScript types are erased, so `as T` validates nothing at runtime | Compare the actual parsed payload with the declared type at the boundary |
| Integers above `Number.MAX_SAFE_INTEGER` lose precision in `JSON.parse` | Compare the raw response text with the parsed ID |
| A date-only ISO string is parsed as UTC; the same string with a time and no offset is local | Print `toISOString()` under two `TZ` values |
| `JSON.stringify` drops `undefined` properties and turns `NaN` into `null` | Compare the object with the bytes actually sent |
| `return promise` inside `try` leaves before it rejects, so the local `catch` never runs | Compare `return work()` with `return await work()` using a rejecting stub |
| `fetch` resolves for HTTP 4xx and 5xx | Check `response.ok` before parsing the body |
| Object spread and `Object.assign` copy one level; nested objects stay shared | Change a nested value in the copy and read the original |
| `includes`, `Set` and `Map` compare objects by reference | Look up a structurally equal but newly created object |
| `length`, `slice` and indexing count UTF-16 units, not characters | Use an emoji or combining accent; compare `s.length` with `[...s].length` |
| Adding a month to the 31st rolls into the following month | Test January 31 plus one month |
| Environment variables are strings, so `"false"` is truthy | Log `typeof` and the parsed value at startup |
| Module-level state is shared by all requests in one process but not between processes or instances | Interleave two users in one process, then compare two processes |
| An `error` event without a listener throws and can end the process | Emit the error in isolation and check who listens |
| Two copies or formats of one package break `instanceof` and shared singletons | Run `npm ls <package>` and compare the resolved paths |
| `fetch` has no overall deadline; Node.js waits up to 300 seconds for headers by default | Call a listener that never answers with `AbortSignal.timeout(<ms>)`, and compare with the failing duration |

## Commands that settle a question

Run them in the environment that fails, or an isolated copy. Dumps and traces can contain private data.

| Question | Command |
|---|---|
| Which version is resolved, and why | `npm ls <package>`, `npm explain <package>` |
| Which file is loaded | `node -p "require.resolve('<package>')"` |
| Where a warning or rejection starts | `node --trace-warnings --enable-source-maps <entry>` |
| Where execution pauses or a value changes | `node --inspect-brk <entry>` |
| Where CPU time goes | `node --cpu-prof <entry>` |
| What stays in memory | `node --heapsnapshot-signal=SIGUSR2 <entry>`, then compare two snapshots |
| Whether types agree with the source | `npx tsc --noEmit` |

## Libraries

[Library traps](libraries.md): data access, queues and HTTP clients commonly used with this language.

## Framework modules

- [Vue playbook](frameworks/vue/playbook.md) · [boundary case](frameworks/vue/boundary-case.md)
- [Nuxt playbook](frameworks/nuxt/playbook.md) · [boundary case](frameworks/nuxt/boundary-case.md)
- [Svelte playbook](frameworks/svelte/playbook.md) · [boundary case](frameworks/svelte/boundary-case.md)
- [SvelteKit playbook](frameworks/sveltekit/playbook.md) · [boundary case](frameworks/sveltekit/boundary-case.md)
- [Angular playbook](frameworks/angular/playbook.md) · [boundary case](frameworks/angular/boundary-case.md)
- [Hono playbook](frameworks/hono/playbook.md) · [boundary case](frameworks/hono/boundary-case.md)
- [Express playbook](frameworks/express/playbook.md) · [boundary case](frameworks/express/boundary-case.md)
- [NestJS playbook](frameworks/nest/playbook.md) · [boundary case](frameworks/nest/boundary-case.md)
- [React playbook](frameworks/react/playbook.md) · [boundary case](frameworks/react/boundary-case.md)
- [Next.js playbook](frameworks/nextjs/playbook.md) · [boundary case](frameworks/nextjs/boundary-case.md)

## Verify

Replay the original trigger, one healthy neighbor and the relevant error or cleanup path with the project's own runner, in the same build and worker mode as the failure.
