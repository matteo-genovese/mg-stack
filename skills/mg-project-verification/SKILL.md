---
name: mg-project-verification
description: Create, repair, or execute repository-specific verification procedures when behavior checks require non-obvious setup or repeated guidance. Adapts to APIs, scripts, CLI tools, libraries, mobile/desktop apps, web apps, and system images. Reuse straightforward existing tests without generating scaffolding.
---

# Project verification

Make it possible for a fresh agent to exercise the requested behavior and inspect the result using this project's real tools. This skill runs in the current coding host; it does not require an external bot service or a particular provider. It does not change delegation, review, or publishing authorization.

## Discover the actual surface

Read applicable instructions, existing verification docs, manifests, entry points, CI, tests and fixtures. Determine the affected user/consumer path, expected observable result, prerequisites and isolation needs. Infer facts from the repository before asking; ask only for missing decisions or access that affect the task.

Choose the smallest meaningful check. Prefer the existing harness and documented commands. Do not introduce a browser, VM, emulator, dependency, or persistent service unless the behavior needs it. For uncertain tool-specific details, consult current official documentation instead of inventing flags. Examples of evidence to seek, not mandatory suites:

| Surface | Exercise | Observe |
| --- | --- | --- |
| API/backend, including FastAPI | Relevant requests through the existing integration harness or a running service | Status/body, auth and validation behavior, persisted or external side effects |
| Python script or CLI | Actual entry point with representative input in temporary state | Exit status, stdout/stderr, resulting files or state; repeatability if required |
| Library | Public caller path with representative fixtures | Return values, errors, compatibility with affected callers |
| Flutter/mobile/desktop | Existing tests plus the affected interaction on an available target when necessary | User-visible behavior and relevant platform integration; identify tested target |
| Web | Affected journey using the existing browser harness when needed and authorized | Actions, resulting UI state, relevant network/storage effects |
| Linux ISO/system image | Build output and affected boot/live/install behavior in isolated virtualization | Artifact identity, boot state, expected system behavior; see [system-images.md](references/system-images.md) |

A project can span several rows. Scope checks to the affected boundaries. An in-process API test does not prove production deployment; a widget test does not prove native integration; an ISO build does not prove bootability. Report those limits when relevant.

## Maintain one local source of truth

If existing instructions work, execute or narrowly update them. Otherwise create `docs/verification.md`, unless repository conventions specify a better location. Link it from the repository's existing `AGENTS.md` or equivalent agent entry point; create a minimal root `AGENTS.md` link if none exists, preserving other instructions. Do not duplicate an existing procedure into a second format just to make it a skill.

Include only facts needed to repeat verification:

- **Scope and success:** affected surfaces, concrete scenario, assertions and meaningful failure cases.
- **Prepare and launch:** exact working directory, dependencies/toolchain, fixtures, configuration names, build/run commands and readiness signal. Never embed secrets. Record unavailable prerequisites explicitly.
- **Environment check:** how to identify the correct instance/build and confirm it is usable; how to avoid touching an unrelated process or resource.
- **Exercise:** exact commands or interactions grounded in actual entry points/selectors (end-to-end real flows, not per-function unit tests). Verify resulting side effects as well as immediate output. Keep setup helpers distinct from the behavior being tested. Follow the real → ephemeral → mock hierarchy: use safely isolated real APIs/DBs/SDKs first, then on-the-fly ephemeral instances, and use fakes/mocks strictly as a last resort at outer boundaries while disclosing what they leave unverified.
- **Evidence:** location for commands, exit codes, observed outputs and relevant logs/artifacts. Record source commit, dirty changes and tested artifact/build identity. Avoid copying credentials or private data into reports; do not commit transient evidence by default.
- **Cleanup:** release only resources owned by this run and keep the evidence. Account for cleanup after failure too.

Add separate scenario files only when the procedure becomes difficult to navigate. Do not generate exhaustive feature catalogs or empty placeholders. Keep unknown steps marked as unverified rather than supplying plausible commands.

## Execute before claiming verification

For a bug, preserve the failing baseline when feasible. Run the documented sequence for the affected scenario, inspect the observed result, then run relevant regression checks. Validate generated instructions by following them through cleanup and confirming the evidence survives. Use explicit timeouts or bounded waits for long-lived processes and stop retrying unchanged failures; report the blocker.

If the required environment is unavailable, keep the procedure as a clearly marked unverified draft, preserve the checks that did run, and state what is needed next. Do not substitute a successful build or mocked test for an unavailable runtime check. A stand-in environment only verifies the boundaries it actually exercises.

Return the files changed, tested source/artifact, checks with PASS/FAIL/NOT_RUN and reasons, evidence paths, and remaining gaps. Required missing verification makes the task's verification status BLOCKED. Do not claim all platforms, hardware, deployment environments, or scenarios were verified from one run.

When the project changes, update the affected procedure with the implementation. Turn recurring mistakes into enforceable checks when justified, rather than expanding global instructions.
