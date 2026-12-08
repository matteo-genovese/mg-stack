---
name: mg-testing
description: How work is tested and verified. E2E-first and lean tests (unit tests only for pure logic), property-based, golden and mutation testing, deterministic time, proof before done, real then ephemeral then mock, fast CI, verification on the real surface, bug-fix reproduction, PASS/FAIL/NOT_RUN/BLOCKED reports. Load before writing tests, verifying a change or reporting results.
---

# Testing and verification

## Tests: few, high-value

Tests cost repo space and CI time.

- **E2E through the real entry point:** a real request through the full stack and DB, the real CLI binary, the public library API. Write this rule into each new project's `AGENTS.md`.
- **Unit tests only for pure logic:** parsers, algorithms, state machines, calculations with no I/O, where a small direct test is cheaper and clearer than an E2E flow. Never for glue, wiring or code that needs mocks to run.
- **Proof first, permanent tests rarely.** Prove each change with a reproduction or a throwaway test that fails before and passes after, then delete it. Commit a test only when it guards a realistic user-facing regression that types, lint and existing tests would miss. Report `Tests kept: none` with the proof when nothing clears the bar.
- **One test per user flow**, not per variation: no input matrices, edge-case suites or duplicate coverage. Extend an existing flow test before adding a new file. Test what users observe, not internals. Reviewers flag redundant or low-value tests for deletion.
- **Real → ephemeral → mock:** real APIs/DBs/SDKs safely isolated (never user or production data), then ephemeral instances torn down per run, mocks only at the outer boundary as a last resort, with what stays unverified documented.
- **CI stays fast:** run only the E2E flows touched by the change on PRs where the runner allows it, the full suite on the main branch; no sleeps or fixed waits in tests. In repos with existing unit tests, keep them green.

## Techniques that replace judgment

Prefer a check that proves something over a reviewer's opinion about the tests.

- **Property-based tests for pure logic:** instead of a list of hand-picked examples, state the property and let the tool search for a counterexample (`hypothesis` in Python, `fast-check` in TS). One property replaces an input matrix.
- **Golden (snapshot) tests** for outputs whose exact form matters: rendered messages, generated files, API payloads. Review every snapshot diff; never update snapshots blindly to make a test pass.
- **Every regression test must fail on the old code.** Before keeping it, revert or disable the fix and show the test fails, then restore. A test that passes either way proves nothing.
- **Mutation testing for important changes:** run it on the changed files to see which deliberate bugs the tests miss (Python: mutmut, with `[tool.mutmut] source_paths = ["<changed package>"]` in `pyproject.toml`, then `uvx mutmut run` and `uvx mutmut results`; TS: Stryker, `bun add -d @stryker-mutator/core` plus its test-runner plugin, then `bunx stryker run --mutate <files>`). Each surviving mutant is a missing assertion or dead code; fix it or justify it in the report.
- **Deterministic time and randomness:** code reads the clock and random sources through something a test can control (an injected clock or `now` parameter, a seed). Tests never depend on today's date: a test with a fixed date that starts failing a week later is a broken test.
- **Contract tests** where one of your apps consumes another's API (bot ↔ backend, frontend ↔ backend): pin the request/response shape on the provider side so a change there fails before it reaches the consumer.

## Verification

Prove that it works for real. A passing build, typecheck or lint is not proof.

- **Before changing behavior:** read the repo's instructions, entry points, build/run commands, CI and tests. Decide what "working" looks like and check it on the real surface: an API request and its side effects, CLI output, an app interaction, a library call, or a built image booted in a VM.
- **Reuse the repo's checks.** If verification needs special setup and the repo has no procedure, create one with the `mg-project-verification` skill; project commands live in the repo.
- **Bug fixes:** reproduce first when feasible, rerun after the fix, check for regressions, and say which failures were already there.
- **Reports and review handoffs** state: source commit and uncommitted changes, build identity, commands and exit codes, observed results, where the evidence is, limitations. Mark each check PASS, FAIL or NOT_RUN with a reason; a required check that can't run is BLOCKED.
- **Cleanup:** remove what the run created but keep the evidence. Isolate parallel runs that share ports, databases, devices, build dirs or state.
