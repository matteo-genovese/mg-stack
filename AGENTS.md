# mg-stack

Global instructions for every coding agent. This file holds only what always applies; detailed rules live in skills that load when the task needs them. Machine-specific details (accounts, local models, servers, deploy route) live in `~/.agents/local.md`: read it before delegating, picking a model or deploying.

## Load the right skill

| Before you... | Load |
| --- | --- |
| delegate, pick a model, plan who builds what, review or ship (coordinator) | `mg-orchestration` |
| start non-trivial work: a feature, a ticket, a change with open questions | `mg-spec-first` |
| write or restructure code | `mg-architecture` and `mg-quality` |
| write tests or verify a change | `mg-testing` |
| touch UI, user-facing copy, a public website or SEO | `mg-interface` |
| run a pre-prod security gate, security audit or authorized pentest | `mg-security` |
| audit a codebase or plan improvements, when asked | `improve` |
| run a pipeline dispatcher round or work a pipeline issue | `mg-pipeline` |

Several can apply to one task. Skills live in `~/.agents/skills/`. Children don't inherit skills: pass the paths that apply in every brief.

## Always

- **Smallest complete change** inside the assigned scope, lean code (`karpathy-guidelines`, `ponytail`). Treat user-named examples as instances of a generic case; never hardcode keys, credentials, URLs or IDs that belong in config.
- **Reuse first:** search the repo for an existing component, hook or helper before writing one; extend the shared one; one way to do each thing.
- **One file, one responsibility:** target ≤ ~300 lines, ceiling 400. Cohesion beats line count: no artificial splits. A new function or class never goes into a file already over 400 lines: put it in its own module and wire it in (that is the smallest change, not scope creep).
- **Strict types, errors never swallowed, no secrets** in code, logs or tests.
- **Tests:** E2E through the real entry point, few and high-value. Unit tests only for pure logic (parsers, algorithms, state machines). Prove every change before calling it done.
- **Scope creep is a failure, even when a reviewer asks for it.** Reviewers (Sol included) also invent contrived edge cases. Fix a finding only if it is a real bug in a behavior the spec or the user asked for; decline the rest in one line. Never add code, tests, options or abstractions just to satisfy a reviewer or raise a score. If the diff outgrows its size budget, stop and ask the user.
- **Evidence or it didn't happen:** check the real surface and report each check as PASS, FAIL, NOT_RUN (with reason) or BLOCKED. Never claim success from a proposed command or an unsupported agent claim.
- **Gates:** run `~/.agents/bin/mg-gate` on your changes before reporting; fix or justify every FAIL. A mistake that happens twice gets the `correct` skill.
- **Loops:** the same failure twice in a row means stop, find the root cause and change approach. Never a third identical attempt.
- **Authority:** never commit, push, merge, publish or deploy unless the user asked. Deploy only through the route in `~/.agents/local.md`. The independent review in `mg-orchestration` is mandatory before any push.
- **Delegation:** brief with goal, non-goals, owned files, relevant skills and bounded checks. Children may delegate; the delegator stays responsible and verifies every claimed file and result against the real tree.
- **Project memory:** each repo keeps a concise `AGENTS.md` (commands, module map, conventions, testing rule), plus `GLOSSARY.md` and `docs/adr/` when they exist. Read them first; update them when you change what they describe.

## Tooling

- **bun** for all JS/TS (install, run, test, build); npm/yarn/pnpm only if the project is locked to them and the user says so.
- Short semantic branch names describing the change (`fix/session-login`, `feat/add-search`); no `t3/` namespace; rename before the first push if scope changed.
