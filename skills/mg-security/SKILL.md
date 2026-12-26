---
name: mg-security
description: Pre-prod security gate, security audit, hardening and authorized pentesting. Static and supply-chain scans (gitleaks, semgrep, trivy), dynamic checks against local or staging targets (nmap, nuclei, OWASP ZAP), and local-model triage with reproducible PoCs. Load before production go-live, high-risk releases or when the user asks for a security audit; never in everyday PR reviews or pipeline:auto Fascia A.
---

# Pre-prod security gate

Deep security verification before production, not on every commit. Everyday secret checks stay in `mg-gate` (`gitleaks` on diff); this skill runs the full pass when shipping matters.

## When to run (and when not to)

- **Run before:** first go-live of a new app or service; a release touching auth, permissions, payments, file uploads, webhooks, public endpoints, secrets handling or Docker/infra/exposed ports; a manual deploy or merge-to-prod on a high-risk milestone; or any explicit user request for a security audit or pentest.
- **Never run** inside the daily commit/review loop (`sol-loop`) or in `pipeline:auto` Fascia A.

## Authorization and target scope (hard rule)

- Active scanners (`nmap`, `nuclei`, `OWASP ZAP`) and custom PoC scripts run **only** on targets explicitly authorized by the user in this session: `localhost` / `127.0.0.1`, a local Docker container, a named staging URL, or an owned infrastructure host.
- **Never scan production** without explicit user confirmation (rate limits, fail2ban/WAF, data mutation, side effects). Never scan third-party targets.
- If target URLs, ports, or isolated test credentials are unclear, stop and ask before launching any active probe.

## Pipeline: two layers

Write raw scanner outputs to a temporary directory (e.g. `mktemp -d /tmp/mg-sec-XXXXXX`) and remove it on cleanup. Never commit scan dumps into the repo, and never send them to free cloud models.

### Layer 1 — Static, secrets and supply chain

Run against the repo checkout and the real built artifact/image:

1. **Full-history secret scan (`gitleaks`):**
   ```sh
   gitleaks git --no-banner --no-color --redact --report-format json --report-path "$OUT/gitleaks.json" .
   ```
2. **SAST (`semgrep`):**
   ```sh
   semgrep scan --config p/security-audit --config p/owasp-top-ten --severity ERROR --json -o "$OUT/semgrep.json" .
   ```
   Add `--config p/dockerfile` when a `Dockerfile` is present. Scope exclusions only for generated/vendor directories already outside source control.
3. **Dependencies, IaC and built image (`trivy`):**
   ```sh
   trivy fs --severity HIGH,CRITICAL --format json -o "$OUT/trivy-fs.json" .
   trivy config --severity HIGH,CRITICAL --format json -o "$OUT/trivy-config.json" .
   trivy image --severity HIGH,CRITICAL --format json -o "$OUT/trivy-image.json" "<image:tag>"
   ```
   Build the real production image first when the project ships containers; mark `trivy image` as `NOT_RUN` only when the repo has no container artifact.

### Layer 2 — Dynamic checks on an authorized live target

Boot the production build locally against an isolated ephemeral DB/config (never production data), or point at the user-approved staging target:

1. **Exposed ports and services (`nmap`):**
   ```sh
   nmap -sV --open -p <ports-or-top-1000> <authorized-host> -oX "$OUT/nmap.xml"
   ```
   Especially important for container stacks, reverse proxies, and newly exposed hosts.
2. **Known CVEs, misconfigs and exposed endpoints (`nuclei`):**
   ```sh
   nuclei -u "<target-url>" -severity medium,high,critical -jsonl -o "$OUT/nuclei.jsonl"
   ```
3. **Web DAST (`OWASP ZAP` via Docker):**
   ```sh
   docker run --rm --network host -v "$OUT:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:stable \
     zap-baseline.py -t "<target-url>" -J zap.json
   ```
   Use `zap-full-scan.py` only against a disposable local or isolated staging instance — never against shared or production environments.

*(Burp Suite is intentionally out of scope: it is a manual GUI/proxy tool and does not belong in an automated agent flow.)*

## Triage and PoC verification (local model)

Raw scanner output is noisy. Never dump raw findings straight into a fix list.

- **Use the local model (`pi`, see `~/.agents/local.md`)** for report triage and PoC verification whenever a local uncensored model is configured there:
  - Keeps attack-surface reports, hostnames, configs and potential secrets strictly on this machine.
  - Spends zero cloud quota on large verbose JSON reports.
  - Avoids false refusals when building concrete verification PoCs (`curl`, Python scripts, Nuclei templates, auth/IDOR/SSRF/XSS/SQLi checks) against the authorized target.
- **Respect local limits:** one `pi` slot at a time (serialize calls); give each slice one report or one small group of candidate findings plus the exact target URL and relevant source files. Use `thinking: "off"` for report filtering/deduplication; `low` only when crafting a non-trivial PoC.
- **Escalate deep logic flaws:** complex multi-tenant authorization, cryptographic design, or race-condition threat modeling still belongs to a frontier model (Coordinator, `Sol`, or `Orchestrator`).

## Evidence, verdict and remediation

Follow the `mg-testing` proof bar:

- Report every check (`gitleaks`, `semgrep`, `trivy fs/config/image`, `nmap`, `nuclei`, `zap`) as `PASS`, `FAIL`, `NOT_RUN` (with reason) or `BLOCKED` (missing tool or unreachable target).
- **Confirmed findings only:** a candidate becomes a confirmed `BLOCKER` or `HIGH` only with concrete proof — exact `file:line` and exploit path, CVE + reachable package/layer, or a reproducible PoC command and observed response. Summarize dismissed false positives in one line each.
- End with an explicit release verdict:
  - **`GO`**: no confirmed `BLOCKER`/`HIGH` findings and all required checks ran.
  - **`NO-GO`**: one or more confirmed `BLOCKER`/`HIGH` findings, or a required check is `BLOCKED`.
- **Fix loop:** confirmed `BLOCKER`/`HIGH` issues return to the normal `mg-orchestration` workflow (smallest fix + regression test where appropriate + `sol-loop`). Re-run the failing PoC or scanner check to prove the fix before authorizing merge or deploy.
- **Cleanup:** stop ephemeral containers, delete test accounts/data created during DAST, and remove `$OUT` once the report is written.
