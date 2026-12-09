---
name: mg-pipeline
description: Issue-driven build pipeline between a Hermes-style ops agent and T3 Code. GitHub labels as the queue, an hourly dispatcher that hands ready issues to worker threads, the worker flow where the ops agent stands in for the user, the auto-merge gate, deploy handoff and failure handling. Load when running a dispatcher round, when a thread is briefed to work a pipeline issue, or when changing the pipeline.
---

# Pipeline

The ops agent (Hermes) owns the outer loop: drafting issues, answering product questions, deploying, verifying and notifying the user. T3 builds. GitHub issues are the queue; the user's only gate is the `pipeline:ready` label. The enabled repos, the Hermes profile of each, its deploy mode and how to reach Hermes are in the **Pipeline** section of `~/.agents/local.md`.

## Labels

| Label | Set by | Meaning |
| --- | --- | --- |
| `pipeline:proposed` | ops agent | Issue drafted: context, expected behavior, edge cases, acceptance criteria |
| `pipeline:ready` | user only | Go. Never set it yourself |
| `pipeline:working` | dispatcher | A worker thread owns the issue |
| `pipeline:blocked` | worker | Stopped; the last issue comment says what is missing |

## Dispatcher round

Runs on a schedule; does no coding itself.

1. Read the repo table in `local.md`. Count open issues labeled `pipeline:working` across all repos: `slots = max_parallel − count` (`max_parallel` in `local.md`). No slot or no `pipeline:ready` issue: report "nothing to do" and stop.
2. Take the oldest `pipeline:ready` issues up to `slots`. For each: remove `pipeline:ready`, `pipeline:proposed` and `pipeline:blocked` (a blocked issue the user marked ready again is retried), add `pipeline:working`, comment `Taken by the pipeline`.
3. Make sure the repo is a T3 project (`t3_project_list`); if not, `t3_project_clone` it under `~/Projects/<name>` and `t3_project_create` it.
4. Launch one top-level worker thread per issue with `t3_thread_launch`: that project, `workspaceStrategy` worktree from `origin/<default branch>` with `startFromOrigin: true`, title `pipeline: <repo>#<n> <issue title>`, `modelSelection` set explicitly to the coordinator model of `mg-orchestration` (never inherited: the dispatcher runs on a cheap or local model), message: `Load mg-pipeline and work <issue URL> as a pipeline worker.`
5. A `pipeline:working` issue whose worker thread no longer exists or has been idle for more than a day goes to `pipeline:blocked` with a comment; tell the ops agent.

## Worker

You are the coordinator of a normal mg-stack task (`mg-orchestration`, `mg-spec-first`, `mg-architecture`, `mg-quality`, `mg-testing`), with these substitutions because the user's gate was the `ready` label:

- **The ops agent stands in for the user.** Ask the project's Hermes profile through the route in `local.md`, one question per call, including the issue URL and what you already know. Post each question and answer as an issue comment. A question Hermes cannot settle (product direction, money, legal, anything irreversible) → **Blocked**.
- **Spec.** Write it as usual (in the repo for important work, otherwise in the PR body) with its file map and size budget. No user approval step: the ready issue is the approval, and the spec must stay inside the issue's scope.
- **Build and review.** Routing, delegation, `sol-loop` and loop budgets as in `mg-orchestration`. The scope-creep rule applies to Hermes too: an answer that widens the issue goes back to the issue as a new `pipeline:proposed` issue, not into this PR.
- **PR.** Branch named after the change, PR body with the spec summary, the checks run (PASS/FAIL/NOT_RUN/BLOCKED) and `Closes #<n>`. No attribution lines.

### Auto-merge gate

Merge (the repo's usual merge method) only when every item holds:

- `sol-loop` leaves no open real bug (declined out-of-scope findings do not count).
- `mg-gate` 0 FAIL on the branch.
- The repo's tests and all CI checks on the PR are green (wait for them with `watch_pull_request`, never a polling loop).
- The diff stays inside the spec's file map and size budget.
- No change under `.github/workflows`, no secret or env change, no data migration that is not additive.

Anything else → **Blocked**, PR left as draft.

### After merge

Ask the project's Hermes to deploy where the deploy mode in `local.md` is manual, and in every case to verify production (health, running commit) and notify the user with the outcome and the PR link; ask it to include the message id the messaging service returned, and treat a missing id as an undelivered notice (say so in the issue comment). Wait for its answer. A failed verification: ask Hermes to roll back, reopen the issue as **Blocked** with the evidence. A good one: make sure the issue is closed and `pipeline:working` removed.

### Blocked

Remove `pipeline:working`, add `pipeline:blocked`, comment what is missing and what was tried (with check output), leave any PR as draft, and ask the project's Hermes to notify the user (same rule: the message id comes back, or the notice counts as undelivered). Then stop: no retries outside the loop budgets.
