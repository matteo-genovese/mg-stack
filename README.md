# mg-stack

Instructions and checks for coding agents. One short `AGENTS.md` that every agent reads, a handful of skills that load only when the task needs them, and a gate script that checks the rules instead of trusting agents to remember them.

Built to run inside [T3 Code](https://github.com/pingdotgg/t3code), which lets one coordinator drive agents from several providers in parallel. Every agent also reads the same rules on its own: Claude Code, Codex, OpenCode, Antigravity and Pi (a local model).

## What you need

- **T3 Code** as the orchestration host. The coordinator playbook (`mg-orchestration`) uses its tools: `orchestrator_capabilities` to see which models and accounts are available, `delegate_task` to hand work to other providers, `watch_pull_request` to follow PRs. Without T3 Code the core rules and skills still apply, but cross-provider delegation has to be done by hand.
- **Provider accounts** connected in T3 Code: Claude (coordinator, Sonnet fallback), Codex (GPT Sol as reviewer), Antigravity (Orchestrator as frontier implementer), OpenCode (free models as default workers). More accounts per provider mean more quota: the coordinator rotates through them when one runs out.
- **Optional:** a local model through [Pi](https://pi.dev) for unlimited mechanical work and anything that must not leave your machine.
- `git`, `jq`, `python3` and `bash` for the installer and `mg-gate`.

## How it works

- **Cheap by default, frontier when it matters.** A coordinator (Opus) writes the spec and routes the work: free OpenCode models and a local model take direct, well-specified tasks; a frontier implementer takes big, important code; an independent reviewer (GPT Sol) checks it before anything ships, and a three-provider council settles hard technical decisions.
- **Spec before code.** Every non-trivial task starts by checking whether the thing already exists, grilling the user until nothing is ambiguous, and writing a spec that is also the delegation plan: which slices run in parallel, who builds each one.
- **Rules that are enforced, not just written.** `mg-gate` checks changed code for size limits, catch-all modules, swallowed errors, type escape hatches and secrets (with `gitleaks` in diff mode when installed). A mistake that happens twice becomes a gate, a type or a lint rule, never more prose.
- **Lean tests.** E2E through the real entry point, unit tests only for pure logic, proof before done, few permanent tests.
- **Where it helps.** In our own small evals (same model with and without mg-stack), simple tasks come out the same either way. The difference shows on the tricky ones: mg-stack agents decline invented review findings instead of bloating the diff, and stop piling code into oversized files. The second only held once `mg-gate` enforced it; written in a skill alone, it was ignored.

## Layout

| Path | What it is |
| --- | --- |
| `AGENTS.md` | Core rules every agent reads, and which skill to load for what |
| `skills/mg-orchestration` | Models, routing, roles, flow, loop budgets, fallback, delegation |
| `skills/mg-spec-first` | Pre-code phase: existence check, behaviors, grilling, spec + delegation plan |
| `skills/mg-architecture` | File responsibility and size, backend layers, frontend slices, refactors |
| `skills/mg-quality` | Definition of Done and the automated gates |
| `skills/mg-testing` | Lean testing and real-surface verification |
| `skills/mg-security` | Pre-prod security gate (SAST, Trivy, DAST, local-model PoC triage) |
| `skills/mg-interface` | UI, copy, public websites, SEO |
| `skills/mg-web-team` | Team, brand strategy and handoffs for new sites and redesigns |
| `skills/mg-pipeline` | Issue-driven pipeline: an ops agent drafts issues, T3 builds, auto-merge gate, deploy handoff |
| `skills/mg-project-verification` | Per-repo `docs/verification.md`: how any agent runs and checks the real project |
| `bin/mg-gate`, `bin/mg_rules.py`, `bin/mg_gitleaks.py` | The gate script, its rules, and optional `gitleaks` integration |
| `bin/mg-ops` | Asks an ops agent (Lari, Nic, Ava) over Slack, installed at `~/.agents/bin/mg-ops`; see `docs/mg-ops.md` |
| `tests/` | Offline helper tests: `python3 tests/test_mg_ops.py` and `python3 tests/test_mg_ops_delivery.py` |
| `templates/` | Import-boundary and dead-code configs for projects (dependency-cruiser, knip, import-linter) |
| `pi/AGENTS.md` | Lean instructions for the local model |
| `local.example.md` | Template for your private overlay |
| `free-models.example.md` | Template for your free-model ledger |

## Install

```sh
git clone https://github.com/matteo-genovese/mg-stack ~/Projects/mg-stack
cd ~/Projects/mg-stack
./install.sh                   # core: links AGENTS.md, skills, gate, hooks
./install.sh --third-party     # also fetch the pinned third-party skills below
./install.sh --security-tools  # also install/check gitleaks, semgrep, trivy, nmap, nuclei (+ docker for ZAP)
```

The installer links `~/.agents/AGENTS.md` to this repo and points `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.config/opencode/AGENTS.md` and `~/.gemini/GEMINI.md` at it. It exposes the skills in `~/.agents/skills`, `~/.claude/skills` and `~/.codex/skills`, links `~/.gemini/config/skills` (Antigravity's global skills folder) to it, and adds the `mg-gate` hook to Claude Code. Anything it replaces is moved to `~/.agents/mg-stack-backups/`, not deleted.

## Private overlay

Accounts, machine names, local model servers and deploy routes never go in this repo. Copy `local.example.md` to `~/.agents/local.md` and `free-models.example.md` to `~/.agents/free-models.md` (the installer does both if they are missing) and fill them in; the core and the skills point there.

## Changing mg-stack

Run `python3 tests/test_mg_ops.py` and `python3 tests/test_mg_ops_delivery.py` for the offline helper tests. Before pushing a change:

- **Instructions and skills:** keep `AGENTS.md` short (it loads in every session; Antigravity truncates rule files above 24,000 bytes). Every `skills/*/SKILL.md` needs a `name` equal to its folder and a `description` that says when to load it. Rename a skill everywhere it is referenced.
- **`install.sh`:** run it twice against a throwaway home (`HOME=$(mktemp -d) ./install.sh`): the second run must print only the done line, and anything replaced must appear under `~/.agents/mg-stack-backups/`.
- **`bin/mg-gate`:** run it on a scratch repo with a known violation (exit 1) and a clean change (exit 0), and pipe a Claude Code Edit payload into `mg-gate --hook` (exit 2 on a violation, 0 otherwise).
- **Privacy:** nothing from your `local.md` (accounts, hosts, company names) in the repo.
- **Develop in a worktree:** the installed links point at this checkout, so develop on a branch in a separate worktree (`git worktree add`) and keep the installed checkout on `main`; a half-finished change would otherwise become everyone's global rules.
- Changes to `install.sh` or `bin/` get an independent review (`sol-loop`) before the push.

## Third-party skills

Fetched at pinned versions by `./install.sh --third-party`. All credit to their authors.

| Skills | Source | Version | License |
| --- | --- | --- | --- |
| `sol-loop`, `council`, `full-send`, `full-stop`, `file-pr`, `babysit-pr`, `leaving-pr-comments`, `takeover`, `modernize`, `catch-up` | [t3dotgg/tstack](https://github.com/t3dotgg/tstack) | `1a1d7b0` | MIT |
| `grilling`, `grill-me`, `grill-with-docs`, `domain-modeling` | [mattpocock/skills](https://github.com/mattpocock/skills) | `9169c92` | MIT |
| `correct`, `blast-radius` | [cursor/plugins (pstack)](https://github.com/cursor/plugins/tree/main/pstack) | `ecaecf2` | MIT |
| `be-delusional` | [DannyMac180/skills](https://github.com/DannyMac180/skills) | `4f66c0a` | MIT |
| `seo`, `seo-page`, `seo-technical`, `seo-audit`, `seo-schema`, `seo-sitemap`, `seo-plan` (the rest of the suite is parked in the backups) | [AgriciDaniel/claude-seo](https://github.com/AgriciDaniel/claude-seo) | `v2.7.1` | MIT |

Also referenced by the `mg-*` skills. Install them from their sources (not pinned by the installer):

| Skills | Source | License |
| --- | --- | --- |
| `better-ui`, `better-typography`, `better-layout`, `better-colors`, `better-accessibility`, `better-writing`, `better-interface` | [jakubkrehel/skills](https://github.com/jakubkrehel/skills) | MIT |
| `design-taste-frontend` (`taste-skill`) | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | see repo |
| `unslop` | [heydamir/unslop](https://github.com/heydamir/unslop) | CC BY 4.0 |
| `stop-slop` | [hardikpandya/stop-slop](https://github.com/hardikpandya/stop-slop) | MIT |
| `karpathy-guidelines` | [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) | MIT |
| `ponytail` | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | MIT |
| `improve` | [shadcn/improve](https://github.com/shadcn/improve) | MIT |
| `react-doctor` | [millionco/react-doctor](https://github.com/millionco/react-doctor) | MIT |

## License

[MIT](LICENSE)

When `mg-ops ask` times out (exit 2) or reports `unknown` (exit 3: the post may have reached Slack), never automatically resend the request. Verify manually, by `request_id` and `channel_id`, whether the agent already executed it before any manual SSH fallback (`docs/mg-ops.md`).
