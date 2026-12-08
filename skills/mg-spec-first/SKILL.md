---
name: mg-spec-first
description: Pre-code phase for any non-trivial work (a feature, a ticket, a change with open questions). Checks whether the thing already exists elsewhere in the code, maps behaviors and edge cases, grills the user until nothing is ambiguous (grill-with-docs), then writes a spec that is also the delegation plan. No code before the user approves. Use before implementing anything that isn't trivial.
---

# Spec first

No code until the spec is approved. The coordinator runs this in its own context, so nothing is lost between the interview and the plan.

## 0. Size it

- **Trivial** (typo, one-line config): skip this skill.
- **Direct** (clear, contained): step 1, then only the questions still open, then a short spec inside the worker's brief.
- **Important** (see `mg-orchestration` routing): every step, spec file in the repo, user approval before any code.

## 1. Check the premise (always, automatic)

Before anything else, check whether the request is already met somewhere. Send read-only free-model explorers in parallel to search the whole codebase for the thing asked and close equivalents, not only where the ticket points: UI elements, routes, endpoints, functions, settings, similar logic. They return `file:line` evidence.

If it already exists, stop and tell the user where it is, with the options (e.g. "the button is on the home page, not in the dashboard: move it, add it here too, or close the ticket?").

## 2. Map behaviors

Explorers (free models) map the area: current behavior, callers, data and state involved, permissions, empty/loading/error states, concurrency, limits and what could break elsewhere. For unfamiliar code, have one explorer write an architecture explanation a senior engineer could work from. Read the repo's `AGENTS.md`, `GLOSSARY.md` and `docs/adr/` when present.

Sketch two different shapes (types, signatures, module boundaries) and keep the one where each piece of state has one owner, each task one way to do it, and callers need to know least.

## 3. Grill the user

Load `grill-with-docs` (it runs `grilling` and `domain-modeling`).

- Ask about **decisions** only; find **facts** yourself or with explorers.
- Ask each round through the harness question tool (`AskUserQuestion` in Claude Code and T3 Code, `request_user_input` in Codex), recommended option first.
- Invent concrete edge-case scenarios to force precise answers ("a user with no projects opens the dashboard: what do they see?").
- Keep `GLOSSARY.md` and ADRs up to date as `domain-modeling` says.
- Done when the frontier is empty: every branch visited, nothing silently assumed.

## 4. Write the spec

`docs/specs/<feature>.md` (or the repo's convention):

- **Goal** and **non-goals**.
- **Behaviors and edge cases**, each with its expected outcome.
- **Contracts:** types, signatures, data shapes, file map (one responsibility per file, existing components to reuse).
- **Acceptance checks:** how each behavior is proven on the real surface.
- **Delegation plan:** one row per slice with id, owned files, depends on, runs in parallel with, worker (free model, `pi` or Orchestrator per `mg-orchestration`), and the integration point with who checks it. Parallel is the default whenever file ownership doesn't overlap: fix shared interfaces first, give each slice its own files, keys or branches, and merge only where results are read. Example: auth and an unrelated dashboard section run in parallel; anything that needs a session waits for auth.
- **Size budget:** expected production lines and test lines, and the file map above as the only files to touch. It is the yardstick the review circuit breaker (`mg-orchestration`) measures against; changing it is a user decision.
- **Open risks.**

## 5. Approval

Summarize the spec and ask for approval through the question tool. No code before the user says yes. Any change of plan during the build goes back into the spec first.
