---
name: mg-architecture
description: How code is structured. One responsibility per file and size limits, domain modules and layers for backends, feature slices and shared primitives for frontends, abstraction only at real boundaries, existing monoliths and refactors, blueprint before code. Load before writing, restructuring or reviewing code.
---

# Architecture

- **One file, one responsibility.** If describing a file needs "and also", split it. Files target ≤ 250-300 lines, hard ceiling 400 (exceptions: generated code, static data/schema tables, cohesive fixtures, marked `mg-gate: allow-large: <reason>`). Functions/components target ~40-60 lines; split past ~80-100 or when they mix concerns. **Cohesion beats line count:** never split code that belongs together just to hit a number.
- **Backend: domain modules** (`modules/<domain>/` or `features/<domain>/`), never god-files like `server.ts`, `routes.ts`, `controllers.ts`. Layers in separate files:
  1. Transport (HTTP/RPC/WS/CLI): parse, validate, call service, format response. No business logic, no queries.
  2. Domain services: rules, workflows, invariants, typed domain errors; independent of transport and storage.
  3. Repositories/adapters: DB, cache, storage, queues, third-party APIs behind narrow typed interfaces.
  4. Schemas/contracts/types: DTOs, validation schemas, error types.
  5. Config/wiring: one typed config module and an explicit composition root; no scattered environment reads, no hidden singletons.
- **Frontend: feature slices + shared primitives** (`components/ui/`, `lib/`):
  1. Pages/routes: thin composition shells.
  2. Feature and presentational components with typed props; split big forms, modals, tables, panels.
  3. State/hooks/controllers: fetching, mutations, state machines, derived view logic, outside view files.
  4. API clients and pure helpers: typed transport, mappers, formatters, calculations.
  5. Types, schemas and design tokens as the single source of truth.
  Never mix raw network calls, reducers, business rules and big view trees in one file. UI primitives (buttons, inputs, modals, tables) always come from the shared `components/ui/`.
- **Abstraction at real boundaries only:** I/O and providers, shared contracts, cross-cutting concerns (auth, errors, logging, validation), logic repeated ≥ 2 times. No `utils`/`helpers`/`common` dumping grounds: name modules by capability (`date-format.ts`, `retry.ts`). Don't leak ORM models, raw HTTP objects or SDK internals across modules. No speculative engines, plugin systems or generic solvers.
- **Model the domain:** each piece of state has one owner and each task one supported way to do it. Design the data shapes and types before the logic; make illegal states unrepresentable where the language allows.
- **Existing monoliths and refactors:** don't pile features into a > 400-line file; extract the new concern into its own module and wire it in minimally. Keep the code tidy: when the coordinator spots a refactor opportunity (oversized or mixed-concern files, duplication, logic in the wrong layer), it evaluates it and does it if it clearly improves the code it touches. Refactors go in their own commit/slice, separate from the feature, with no behavior change and the same checks and review. Larger refactors beyond the touched area become their own important task; tell the user. A refactor that is its own task starts with the coordinator running `be-delusional` before `mg-spec-first`: lever radical subtraction or total systematization, hard invariant "no behavior change", proof bar = the existing suites, the touched E2E flows and `mg-gate` green. Its target (e.g. half the lines, one module per concern) becomes the spec's goal and size budget, approved by the user with the spec. Never on feature work or the small tidy-ups above.
- **Enforced, not just written:** the layer rules, module boundaries and catch-all ban above are checked per repo by import-boundary tools (`mg-quality`, templates in `~/.agents/templates/`). When a rule here keeps being broken, encode it there.
- **Blueprint first:** for any non-trivial feature, define directory layout, file list (one line each) and contracts before coding (the `mg-spec-first` spec holds them). Sketch two shapes and keep the one where callers need to know least. Small files also keep cheap-model slices inside their budget.
