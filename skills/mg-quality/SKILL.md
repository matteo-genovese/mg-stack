---
name: mg-quality
description: The code quality bar (Definition of Done) and its automated gates. Strict types, error handling, clarity, reuse and consistency, dependencies, security, performance, mg-gate, linter/CI setup and the correct skill for recurring mistakes. Load before writing, reviewing or finishing any code change.
---

# Code quality

## Definition of Done

Done only when all hold. The coordinator checks before review; Sol flags violations in touched code as `P1`/`P2`.

- **Types:** the strictest static typing the language offers, from day one (strict compiler or checker mode, annotations wherever the language has them). No escape hatches that silence the type system (dynamic/any types, unsafe casts, type-ignore or lint-disable comments) without a reason on the same line. Validate untrusted input at boundaries, trust types inside.
- **Errors:** never swallowed (empty catch/rescue/except blocks, ignored results, unawaited async work). Typed domain errors mapped to transport in one place, actionable context, fail fast on invalid state. Partial failure handled deliberately (per-task results, timeouts, backoff retries only for idempotent I/O). Operations that may be retried or interrupted converge to the same end state.
- **Clarity:** intention-revealing names, early returns, named constants instead of magic values, comments that explain *why*. No dead or commented-out code, debug prints, or TODOs without an issue reference.
- **Consistency and reuse:** follow the repo's patterns, formatter and lint config; never add a second way to do the same thing (second HTTP client, state library, error style, button or modal). Before writing anything, search the repo for an existing component, hook or helper and use it; extend the shared one instead of duplicating or restyling it.
- **Dependencies:** only when stdlib/existing deps can't reasonably do it; justify in the report; maintained, widely used packages; lockfiles committed.
- **Security and data:** no secrets in code, logs or tests; parameterized queries; authorization in the service layer; least privilege; no PII in logs. Pre-prod security gates and authorized penetration testing live in `mg-security` (never inside everyday review loops).
- **Performance basics:** no N+1 or unbounded queries (paginate), no sync I/O on hot paths, no work in render loops; measure before optimizing further.
- **Gates green:** format, lint (no new warnings), typecheck, build, the touched E2E flows, and `mg-gate`.
- **React projects:** run the `react-doctor` skill (with `bunx`, not `npx`) in the coordinator check and give its findings on touched code to the reviewer.

## Automated gates

Rules checked by tools, so we don't rely on agents remembering them.

- **`~/.agents/bin/mg-gate`:** run from inside the repo. Checks the changed files for the size limit (including any new top-level definition added to a file already over 400 lines), catch-all modules (`utils`, `helpers`, `common`) and, in the added lines, the violations above plus secrets (test fixtures on test paths are exempt from the `secret-literal` check while real key formats are not; `any` is accepted only with an `eslint-disable... -- reason` on the same or previous line). In diff mode it also runs `gitleaks` (when installed; warns if missing) across branch commits since `base`, staged/unstaged diffs and untracked non-ignored files so secrets in non-source configs are caught daily (use `# gitleaks:allow` or `.gitleaksignore` for intentional fixtures). Exit 1 = FAIL. `--base <ref>` picks what to compare against (default: merge-base with `origin/HEAD`). Every implementer runs it before reporting; the coordinator attaches its output to the review; a FAIL is fixed or justified to the reviewer, never ignored.
- **Claude Code** runs it after every Edit/Write through a PostToolUse hook and sees FAILs immediately.
- **Linter and CI in each project:** a new project turns on the strictest linter and type checker of its language from day one and runs lint, typecheck and E2E in CI. Example rules: ESLint `max-lines: 400`, `max-lines-per-function: 100`, `no-empty`, `no-explicit-any`, `ban-ts-comment`, `no-floating-promises`; Ruff `E722`, `BLE`, `PGH003`.
- **Architecture as checks, not prose:** every repo enforces its import boundaries and finds dead code with tools, from `~/.agents/templates/` (copy, then adapt paths and module names; they fail on the same violations `mg-architecture` describes):
  - TypeScript/JavaScript: `ts/.dependency-cruiser.cjs` (circular imports, catch-all modules, transport skipping services, inner layers importing transport, reaching into another module's internals; needs `bun add -d dependency-cruiser typescript`, run `bunx depcruise src --config .dependency-cruiser.cjs`) and `ts/knip.json` (unused files, exports, dependencies; `bunx knip`).
  - Python: `python/.importlinter` (layers per domain module, transport not calling repositories; `uvx --from import-linter lint-imports`) and `uvx vulture <package> --min-confidence 80` for dead code.
  Wire them into the repo's lint script and CI next to typecheck and tests. Delete dead code they find instead of leaving it for agents to copy.
- **New language:** `mg-gate` only knows JS/TS and Python patterns. When adopting another language, add its patterns to `~/.agents/bin/mg_rules.py`; size, catch-all and secret checks already work on any source file.
- **Recurring mistakes:** a mistake that happens twice becomes a gate or lint rule, not more prose. Run the `correct` skill: it fixes the mistake at the highest level that works (architecture, then types, then a lint whose message names the fix, then a behavior test, docs last) and keeps a table in the repo's `AGENTS.md` pairing each rule with what enforces it.
