# Local overlay (private)

Copy to `~/.agents/local.md` and fill in. This file is never committed: it holds what is specific to your machines and accounts. The core `AGENTS.md` and the `mg-*` skills point here.

## Accounts

One line per provider instance, as `orchestrator_capabilities` shows them (match by display name; IDs can change).

- Antigravity: `antigravity` (<display name>), `antigravity_2` (<display name>)
- Codex: `codex` (<display name>), `<instance id>` (<display name>)

## Local model (`pi`)

- Identifier: `<provider/model-id>`
- Server: `<host:port>`, quantization `<quant>`
- Limits: keep input ≤ ~<N>k tokens per slice; one inference slot.
- `thinking`: `off` for mechanical work, `low` for a chore with some logic or a retry; never the host default if it is slow.
- Security (`mg-security`): note here if the local model is uncensored and designated for scanner triage + authorized PoC verification.

## Free model ledger

`~/.agents/free-models.md` (default model, trials, verdicts).

## Deploy route

How to deploy, who owns it, and what never to do by hand. Example:

- Never deploy by hand. SSH into `<host>` and ask the profile that owns the project: `<command>`.
- Profiles: `<profile>` for `<projects>`; `<profile>` when unsure.
- Deploy only when the user asked for it.

## Other machines

Which machines exist, what may and may not run there.

## Pipeline (`mg-pipeline`)

- Reach the ops agent: `<command that asks a profile one question and prints the answer>`, one line per profile. With `mg-ops`: `~/.agents/bin/mg-ops ask <target> --project <label> "<question>"`; on exit 2 or 3 never resend or switch to SSH, reconcile first (`docs/mg-ops.md`).
- `max_parallel`: 2
- Notifications: `<how each ops profile messages the user>`.

| Repo | Ops profile | Deploy after merge |
| --- | --- | --- |
| `<owner/repo>` | `<profile>` | automatic (CI → registry → auto-update); ops agent verifies |
| `<owner/repo>` | `<profile>` | manual: `<what the ops agent runs>` |
