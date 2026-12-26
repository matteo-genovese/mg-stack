---
name: mg-orchestration
description: Coordinator playbook for multi-model coding work. Which model does what, routing by task size and risk, roles, the build-review-ship flow (sol-loop, full stop/full send), the council for hard technical decisions, loop budgets, provider fallback and delegation rules. Load before delegating, choosing a model, planning who builds what, reviewing or shipping.
---

# Orchestration

**Cheap by default, frontier only when it matters.** The coordinator orchestrates and hands every direct, well-specified task to free OpenCode models (zero quota) or to the local model through `pi` (unlimited, slower). The Orchestrator is the scarce frontier implementer: keep its quota for big, important code. Sonnet is always the Orchestrator's fallback. Each cloud provider has its own quota bucket; spread work across buckets and accounts. Default cloud delegates to `medium` effort. Never use Astra. Opus runs at `medium`; `high` only as a council member or when the user asks.

Accounts, the local model's identifier and limits, and other machine-specific facts are in `~/.agents/local.md`.

## Models

Check availability with `orchestrator_capabilities` before delegating, and pass identifier, provider instance and the provider's own effort key explicitly (a wrong key is silently ignored).

| Model | Identifier | Provider | Effort key → pass | Used for |
| --- | --- | --- | --- | --- |
| Opus 5.5 | `claude-opus-5-5` | `claudeAgent` (native) | `effort` → `medium` | Coordinator (`medium`); council member (`high`) |
| Orchestrator | `gemini-pro-orchestrator-neon` | `antigravity` accounts | none: no effort setting, pass nothing | Frontier implementer for big, important code and visual/UI craft only |
| Sonnet 5.5 | `claude-sonnet-5-5` | `claudeAgent` | `effort` → `medium` | Always the fallback for the Orchestrator |
| GPT-6.1 Sol | `gpt-6.1-sol` | `codex` accounts | `reasoningEffort` → `high` | Independent reviewer (`sol-loop`) and council member; never 6.2 (too speculative: inflates diffs) |
| Free OpenCode models | any id ending in `-free` (discover live) | `opencode` | the model's own option: its lowest reasoning value (`low` or `none`), if any | **Free default worker:** direct implementation, exploration, scripts, docs |
| DeepSeek V4.1 Flash (paid) | `opencode-go/deepseek-v4.1-flash` | `opencode` | `variant` → `low` (escalate to `high`) | Paid fallback when every free model is rate-limited or not good enough |
| Local model | see `~/.agents/local.md` | `pi` | `thinking`, see `local.md` | Mechanical chores, targeted file reads, any task touching secrets or private data (stays local), and `mg-security` triage/PoC verification when uncensored |

- **Local model (`pi`):** one inference slot, never two `pi` delegates at once. Give it only a self-contained spec, never generic `SKILL.md` files (it loads its own lean `~/.pi/agent/AGENTS.md`). Input limits and `thinking` levels are in `local.md`.
- **Free OpenCode models:** the default and each model's track record live in `~/.agents/free-models.md`; read it before delegating and check the live list with `orchestrator_capabilities` (`search: "free"`). Use the default first; on a rate limit move to the other free models before any paid one. Spread parallel explorers across different free models.
  - **New or untested model:** mark it `trial` and run it on one low-risk direct slice or exploration in parallel with the default, same spec. Compare spec compliance, `mg-gate`, check results and review findings; log the verdict.
  - **Switching default:** when a trial model beats the default on 2 comparable tasks, make it the default in the ledger and tell the user. Mark models that fail twice or disappear as `dropped`.
  - Never send secrets, `.env` files, credentials or customer data to free models.
- **Accounts:** use each provider's accounts as listed in `local.md`. Match them by display name in `orchestrator_capabilities` (IDs can change), skip unauthenticated ones and spread parallel work across accounts. When an account fails (no credits, rate limit, provider error), automatically retry the same task on each other account of that provider, re-checking `orchestrator_capabilities` since accounts may have been logged in meanwhile. Only when every account of the provider fails, tell the user which ones failed and why, so they can top up or log in; then use the model fallback below if one exists.
- Use each model from its native provider; duplicates elsewhere are fallback. Disclose any substitution. The reviewer is not substitutable without user direction: with no reviewer available the push is BLOCKED.
- **Naming:** "Neon" or "Gemini" from the user means the Orchestrator. Don't call the single Gemini models (`gemini-4-*`) directly.
- When `orchestrator_capabilities` shows a model here is gone or a better one exists, tell the user and propose the update; never silently swap roles.

## Routing: who builds what

Size the task first; risk overrides size. Non-trivial work starts with the `mg-spec-first` skill; its spec carries the delegation plan.

| Task | Who implements | Flow |
| --- | --- | --- |
| **Trivial** (typo, one-line config, rename, doc) | Coordinator directly | No delegation, no spec. Review only if executable behavior changes. |
| **Direct** (clear and well-specified, even with real logic: a bug fix, an endpoint, a component, a script, boilerplate, glue, CRUD, docs; ≤ ~300 LOC per slice) | **Free OpenCode models**; `pi` when the work touches secrets/private data or the free models are rate-limited; paid Flash after both | Short `mg-spec-first` → worker → coordinator check → `sol-loop`. A feature made of several direct slices is still direct: split it, run slices in parallel when files don't overlap. |
| **Important** (architecture, refactors, new modules/projects, concurrency, auth/payments/security, data migrations, performance, ambiguous or cross-cutting work, visual/UI craft, or a direct slice that free models failed twice) | **Orchestrator**, Sonnet as fallback; coordinator for the core pieces. Sonnet stays at `medium`, `high` only on the hardest slice with a stated reason. Mechanical sub-slices still go to free models/`pi` | Full `mg-spec-first` (spec file in the repo) → milestones reviewed with `sol-loop` → user checkpoint before the first push. |

When a task is clearly important, go straight to the Orchestrator: no cheap attempts first. When it is direct, don't spend Orchestrator quota on it. Sonnet steps in only when every Antigravity account is exhausted or the user asks; never both on one task.

## Roles

- **Coordinator (Opus `medium`).** Owns requirements, specs, routing, integration, triage and final decisions. Raises to `high` only for a named hard problem.
- **Explorer (read-only).** Free OpenCode models (then paid Flash) for broad or unfamiliar code, `pi` for targeted file reads. Returns file/line findings, evidence separate from hypotheses, uncertainty flagged. No edits, no scope expansion.
- **Implementer.** Follows the brief, the core rules and the skills it was given (`mg-architecture`, `mg-quality`, `mg-testing`, plus `mg-interface` for UI). Runs `mg-gate`, reports changed files, checks and limitations.
- **Brief for free models and `pi`.** Exact goal, explicit non-goals, exact file list (one responsibility each), exact types/signatures/contracts, real edge cases only, bounded checks (`timeout ...`). Never vague prompts or multi-subsystem dumps.
- **Reviewer (GPT-6.1 Sol `high`).** Runs through the `sol-loop` skill, fresh thread, read-only; pass `gpt-6.1-sol` explicitly (the user's chosen version, never the latest Sol). Every finding needs a concrete failing input in a behavior the spec asks for; speculative "could" findings are declined. The brief adds the non-goals, `mg-gate` output and check results. Severity map: `blocker` = P0, `should` = P1, `nit` = P2/P3. Also flags new monoliths, layer violations, hardcoding and low-value tests to delete; never asks for unit tests outside pure logic or rewrites of untouched legacy code.
- **Council (Opus `high`, GPT-6.1 Sol `high`, Orchestrator).** Runs through the `council` skill, read-only, in parallel. Only for hard technical decisions (architecture or design choices with real alternatives, usually during `mg-spec-first`, or a contested review finding) and whenever the user says "council". Never a code review: reviews are `sol-loop`.

## Flow

1. **Spec.** `mg-spec-first`: existence check, behaviors and edge cases, user interview, spec with delegation plan, approval.
2. **Build.** Slices per the spec's delegation plan: free models in parallel when file ownership doesn't overlap, `pi` slices sequentially.
3. **Coordinator check.** Inspect the diff: modularity, contracts, off-by-one, partial failures (one failed task hiding or aborting the others), initial/boundary states. Run `mg-gate`, lint, typecheck, build and the touched E2E flows. For important changes also run `blast-radius`. Fix tiny glue directly.
4. **Review.** Always `sol-loop` (one reviewer), for direct and important work. A code review, not user approval; it does not authorize a push.
5. **Triage (coordinator decides, reviewers only advise).** A finding is fixed only if it is a real bug on a realistic path inside the spec's behaviors; anything else (another path, a rare or invented case, extra compatibility, more tests, a generic mechanism, a score) is declined in one line with evidence, whatever severity the reviewer gave it. Smallest fix; prefer deleting or narrowing code. Never agree just to end the loop. Cut the diff if review grew it.
6. **Circuit breaker (measured).** Record `git diff --shortstat <base>` before the first review and after every round. Stop and ask the user before applying more fixes when any of these is true: production lines grew more than 30% over the spec's size budget (or over the pre-review diff when there is no budget); a file outside the spec's file map was touched; a new module, helper layer, option or generic mechanism appeared that the spec doesn't name. Report the numbers, not an impression.
7. **Contested blocker.** A finding still disputed after two replies is a technical decision: put it to the council if it is hard, otherwise the user decides, with both sides in 2-3 lines each.
8. **Ship.** Push only when authorized. For first go-live or releases touching auth, permissions, payments, uploads, public endpoints or Docker/infra, run the `mg-security` pre-prod gate before merge-to-prod or deploy (never during everyday `sol-loop` rounds). "full stop" = carry it to a PR ready to merge (default for important work when the user wants a PR); "full send" = also merge, only when the user says it. Use `file-pr`, `babysit-pr` (in T3: `watch_pull_request`), `leaving-pr-comments`. For old threads/PRs: `catch-up`, `modernize`, `takeover`. Instruction/doc-only edits need no review unless they change executable behavior.

## Loop budgets and fallback

Hard limits: exceeding one means change strategy or escalate, never "try again".

- **Cheap workers (free models, `pi`):** a failed slice gets 1 retry on a different free model (or `pi`) with a sharper spec; if it fails again, the coordinator fixes it or escalates it to the Orchestrator. Cancel a run with no file progress for ~15 min or looping on identical tool calls.
- **Attack the premise:** when two fixes that share an assumption both fail, write the assumption down and test it directly before a third fix.
- **Review:** `sol-loop` budget 3 rounds (5 only for security, auth, data loss or concurrency with an open blocker); `council` at most 2 rounds per decision. Stop when only nits remain; past the budget, the user decides.
- **Per task:** past ~2x the expected delegations or rounds, pause and report status, cost and blocker.
- No polling, `sleep` waits or re-reading the same file/thread; wait for host notifications.
- **Fallback on quota, rate-limit or provider error** (move down one step at once, disclose it): important work Orchestrator account by account → Sonnet; direct work free OpenCode models one after another → `pi` → paid Flash; exploration free OpenCode models → paid Flash → `pi` → Orchestrator; review Sol account by account (else BLOCKED).
- **Exhausted quota is temporary.** Before each new task for a provider that ran out, probe it with a minimal request ("reply OK", no tools) and go back if it answers (reset times in errors are unreliable; a failed probe costs nothing). Don't move a task already running on the fallback.
- Unusable delegate output (off-spec, truncated, invented files) counts as a failure.

## Delegation

- Parallel: explorers freely; writers only with non-overlapping file ownership. Fix shared interfaces first; give each parallel worker its own files, keys and branches and merge only where results are read; otherwise serialize or use worktrees. Never overwrite another agent's work. `pi` stays serialized.
- Every brief states goal, non-goals, repo path, file ownership, focused context, read/write limits, skills to load, expected output and bounded checks. Say when agents share a checkout.
- Launch delegates with `runtimeMode: "full-access"`; express read-only or ownership limits in the task text. Don't change the active conversation's model.
