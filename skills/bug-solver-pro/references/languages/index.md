# Stack index

Pick the stack that executes the failing path, not every stack in the repository. `python3 "<skill-root>/scripts/detect_stack.py" <project>` lists declared candidates.

**Repairs in recipes are directions, not permission.** If one changes the existing flow, follow [flow changes](../12-communication.md#changing-an-existing-flow) first.

**Reading order:** language guide (traps, diagnostic commands) → framework `playbook.md` (recipes) → `boundary-case.md` (one deeper trap) → `guide.md` (wider mapping) → `docs.md` (official contracts). Stop as soon as a recipe matches the evidence. A matching recipe is still a hypothesis until its probe supports it.

Open a language's library traps when an ORM, queue or HTTP client owns the first wrong value. `search.py` does not index guides or library files.

All four framework files sit in the same folder: `references/languages/<language>/frameworks/<framework>/`.

| Language | Libraries | Framework playbooks |
|---|---|---|
| [JavaScript / TypeScript](javascript-typescript/guide.md) | [traps](javascript-typescript/libraries.md) | [Express](javascript-typescript/frameworks/express/playbook.md) · [NestJS](javascript-typescript/frameworks/nest/playbook.md) · [Hono](javascript-typescript/frameworks/hono/playbook.md) · [React](javascript-typescript/frameworks/react/playbook.md) · [Next.js](javascript-typescript/frameworks/nextjs/playbook.md) · [Vue](javascript-typescript/frameworks/vue/playbook.md) · [Nuxt](javascript-typescript/frameworks/nuxt/playbook.md) · [Svelte](javascript-typescript/frameworks/svelte/playbook.md) · [SvelteKit](javascript-typescript/frameworks/sveltekit/playbook.md) · [Angular](javascript-typescript/frameworks/angular/playbook.md) |
| [Python](python/guide.md) | [traps](python/libraries.md) | [Django](python/frameworks/django/playbook.md) · [FastAPI](python/frameworks/fastapi/playbook.md) · [Flask](python/frameworks/flask/playbook.md) |
| [PHP](php/guide.md) | [traps](php/libraries.md) | [Laravel](php/frameworks/laravel/playbook.md) · [Symfony](php/frameworks/symfony/playbook.md) |
| [Java](java/guide.md) | [traps](java/libraries.md) | [Spring](java/frameworks/spring/playbook.md) |
| [C# / .NET](csharp/guide.md) | [traps](csharp/libraries.md) | [ASP.NET Core, EF Core](csharp/frameworks/aspnet-core/playbook.md) |
| [Go](go/guide.md) | [traps](go/libraries.md) | [Gin](go/frameworks/gin/playbook.md) · [Echo](go/frameworks/echo/playbook.md) |
| [Rust](rust/guide.md) | [traps](rust/libraries.md) | [Axum](rust/frameworks/axum/playbook.md) · [Actix Web](rust/frameworks/actix-web/playbook.md) |
| [Ruby](ruby/guide.md) | [traps](ruby/libraries.md) | [Rails](ruby/frameworks/rails/playbook.md) |

## Special cases

- **Mixed stack:** combine only the modules on the failing path, such as Next.js with React.
- **Unlisted framework, ORM, broker or runtime:** use [stack semantics](../14-stack-semantics.md) and [adaptive research](../13-research-adaptive.md). Do not borrow a neighboring framework's behavior.
- **Version or contract in doubt:** use the module's `docs.md` through the [documentation workflow](../framework-documentation.md).
- **Adding a module:** see the [module template](../maintenance/stack-module-template.md). This is maintenance work, not part of fixing a user's bug.
