"""Optional gitleaks integration for mg-gate diff mode."""

import json
import os
import shutil
import subprocess

from mg_rules import Finding

LEAK_EXIT_CODE = 2
GITLEAKS_FLAGS = (
    "--no-banner", "--no-color", "--redact",
    "--exit-code", str(LEAK_EXIT_CODE),
    "-f", "json", "-r", "-",
)
GITLEAKS_TIMEOUT_SECONDS = 30


def _run_gitleaks(args: list[str], cwd: str) -> tuple[list[dict], str | None]:
    """Run one gitleaks invocation and return (raw findings, error message or None)."""
    try:
        result = subprocess.run(
            ["gitleaks", *args, *GITLEAKS_FLAGS],
            cwd=cwd,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=GITLEAKS_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return [], f"gitleaks {' '.join(args)} timed out after {GITLEAKS_TIMEOUT_SECONDS}s"
    except OSError as error:
        return [], f"failed to run gitleaks: {error}"

    if result.returncode == 0:
        return [], None
    if result.returncode != LEAK_EXIT_CODE:
        detail = (result.stderr or result.stdout or f"exit {result.returncode}").strip().splitlines()
        msg = detail[-1] if detail else f"exit {result.returncode}"
        return [], f"gitleaks {' '.join(args)} failed: {msg}"

    raw = (result.stdout or "").strip()
    if not raw or raw == "null":
        return [], f"gitleaks {' '.join(args)} reported leaks (exit {LEAK_EXIT_CODE}) with empty output"
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as error:
        return [], f"gitleaks {' '.join(args)} returned invalid JSON: {error}"
    if not isinstance(parsed, list):
        return [], f"gitleaks {' '.join(args)} returned unexpected JSON shape"
    return parsed, None


def _to_findings(items: list[dict], fallback_path: str | None = None) -> list[Finding]:
    findings: list[Finding] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        path = item.get("File") or fallback_path or "<unknown>"
        line = item.get("StartLine")
        line_no = line if isinstance(line, int) and line > 0 else None
        rule_id = item.get("RuleID") or "secret"
        commit = item.get("Commit") or ""
        suffix = f" (commit {commit[:8]})" if commit else ""
        findings.append(Finding(
            "FAIL",
            path,
            line_no,
            f"gitleaks:{rule_id}",
            f"secret detected by gitleaks ({rule_id}){suffix}; remove or rotate it",
        ))
    return findings


def _dedupe(findings: list[Finding]) -> list[Finding]:
    seen: set[tuple[str, int | None, str, str]] = set()
    unique: list[Finding] = []
    for f in findings:
        key = (f.path, f.line, f.rule, f.message)
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique


def check_gitleaks(cwd: str, base: str | None, has_head_commits_since_base: bool,
                   untracked: list[str]) -> list[Finding]:
    """Scan commits since base, staged/unstaged git diffs, and untracked non-ignored files."""
    if shutil.which("gitleaks") is None:
        return [Finding("WARN", ".", None, "gitleaks-missing",
                        "gitleaks not installed; secret scan fell back to basic regexes")]

    scans: list[tuple[list[str], str | None]] = [
        (["git", "--pre-commit"], None),
        (["git", "--staged"], None),
    ]
    if base and has_head_commits_since_base:
        scans.append((["git", f"--log-opts={base}..HEAD"], None))
    repo_config = os.path.join(cwd, ".gitleaks.toml")
    dir_config_args = (
        ["--config", repo_config]
        if not os.environ.get("GITLEAKS_CONFIG")
        and not os.environ.get("GITLEAKS_CONFIG_TOML")
        and os.path.isfile(repo_config)
        else []
    )
    for path in untracked:
        full = os.path.join(cwd, path)
        if os.path.isfile(full) and not os.path.islink(full):
            scans.append((["dir", *dir_config_args, path], path))

    findings: list[Finding] = []
    for args, fallback in scans:
        items, error = _run_gitleaks(args, cwd)
        if error:
            findings.append(Finding("FAIL", fallback or ".", None, "gitleaks-error", error))
        else:
            findings.extend(_to_findings(items, fallback))
    return _dedupe(findings)
