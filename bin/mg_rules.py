"""Factory quality rules: which files are source, size limits and forbidden patterns in added code."""

import re
from dataclasses import dataclass

HARD_LIMIT = 400
SOFT_LIMIT = 300
ALLOW_LARGE_MARKER = "mg-gate: allow-large"

SOURCE_EXTENSIONS = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte",
    ".py", ".go", ".rs", ".java", ".kt", ".swift", ".rb", ".php", ".cs",
    ".lua", ".luau", ".c", ".cc", ".cpp", ".h", ".hpp", ".dart", ".sh",
}
EXCLUDED_PATH_PARTS = (
    "/node_modules/", "/dist/", "/build/", "/vendor/", "/generated/",
    "/__generated__/", "/migrations/", "/.next/", "/target/",
)
EXCLUDED_SUFFIXES = (".d.ts", ".min.js", ".gen.ts", ".generated.ts", "_pb2.py")
CATCH_ALL_NAMES = {"utils", "helpers", "common", "misc", "stuff"}

JS_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte"}
PY_EXT = {".py"}


@dataclass(frozen=True)
class Rule:
    name: str
    level: str  # "FAIL" or "WARN"
    pattern: re.Pattern
    extensions: frozenset | None  # None = every source file
    message: str


def _rule(name, level, regex, extensions, message):
    exts = frozenset(extensions) if extensions else None
    return Rule(name, level, re.compile(regex), exts, message)


RULES = (
    _rule("no-any", "FAIL", r"(:\s*any\b|\bas\s+any\b|<any>|\bany\[\])", JS_EXT,
          "explicit `any`; use a real type or `unknown` + narrowing"),
    _rule("ts-directive-reason", "FAIL", r"@ts-(ignore|nocheck|expect-error)\s*(\*/)?\s*$", JS_EXT,
          "@ts-* directive without a reason on the same line"),
    _rule("eslint-disable-reason", "FAIL", r"eslint-disable(-next-line|-line)?(?![^\n]*--\s*\S)", JS_EXT,
          "eslint-disable without `-- reason`"),
    _rule("empty-catch", "FAIL", r"catch\s*(\([^)]*\))?\s*\{\s*\}|\.catch\(\s*\(\s*\w*\s*\)\s*=>\s*(\{\s*\}|undefined|null)\s*\)",
          JS_EXT, "swallowed error (empty catch)"),
    _rule("debugger", "FAIL", r"^\s*debugger\s*;?\s*$", JS_EXT, "leftover `debugger`"),
    _rule("console-log", "WARN", r"\bconsole\.log\(", JS_EXT, "console.log left in code; use the project logger"),
    _rule("bare-except", "FAIL", r"^\s*except\s*:", PY_EXT, "bare `except:`"),
    _rule("except-pass", "FAIL", r"^\s*except\b[^:]*:\s*pass\s*$", PY_EXT, "swallowed exception (`except ...: pass`)"),
    _rule("type-ignore-reason", "FAIL", r"#\s*type:\s*ignore\s*$", PY_EXT,
          "`# type: ignore` without an error code or reason"),
    _rule("py-debugger", "FAIL", r"\b(breakpoint\(\)|pdb\.set_trace\(\))", PY_EXT, "leftover debugger call"),
    _rule("todo-ref", "WARN", r"\b(TODO|FIXME|XXX)\b(?!.*(#\d+|[A-Z][A-Z0-9]+-\d+|https?://))", None,
          "TODO/FIXME without an issue reference"),
    _rule("secret-literal", "FAIL",
          r"(?i)(api[_-]?key|secret|passw(or)?d|access[_-]?token|auth[_-]?token)\w*\s*[:=]\s*['\"][^'\"\s]{12,}['\"]",
          None, "hardcoded secret-looking literal; use config/secrets"),
    _rule("private-key", "FAIL", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", None, "private key in source"),
    _rule("aws-key", "FAIL", r"\bAKIA[0-9A-Z]{16}\b", None, "AWS access key in source"),
)


@dataclass(frozen=True)
class Finding:
    level: str
    path: str
    line: int | None
    rule: str
    message: str


def extension_of(path: str) -> str:
    name = path.rsplit("/", 1)[-1]
    return "." + name.rsplit(".", 1)[-1] if "." in name else ""


def is_source(path: str) -> bool:
    normalized = "/" + path.lstrip("./")
    if any(part in normalized for part in EXCLUDED_PATH_PARTS):
        return False
    if normalized.endswith(EXCLUDED_SUFFIXES):
        return False
    return extension_of(path) in SOURCE_EXTENSIONS


def check_catch_all_name(path: str, is_new: bool) -> list[Finding]:
    stem = path.rsplit("/", 1)[-1].split(".", 1)[0].lower()
    if is_new and stem in CATCH_ALL_NAMES:
        return [Finding("FAIL", path, None, "catch-all-module",
                        f"new catch-all module `{stem}`; name it by its concrete capability")]
    return []


def check_size(path: str, text: str, previous_lines: int | None) -> list[Finding]:
    """Fail when this change pushes a file past the hard limit; legacy monoliths only warn."""
    head = "\n".join(text.splitlines()[:5])
    if ALLOW_LARGE_MARKER in head:
        return []
    count = len(text.splitlines())
    if count > HARD_LIMIT:
        crossed = previous_lines is None or previous_lines <= HARD_LIMIT
        if crossed:
            return [Finding("FAIL", path, None, "file-size",
                            f"{count} lines (> {HARD_LIMIT}); split by responsibility "
                            f"or add `{ALLOW_LARGE_MARKER}: <reason>` in the first 5 lines")]
        if previous_lines is not None and count > previous_lines:
            return [Finding("WARN", path, None, "file-size",
                            f"legacy monolith grew {previous_lines}→{count} lines; extract the new concern")]
        return []
    if count > SOFT_LIMIT and (previous_lines is None or previous_lines <= SOFT_LIMIT):
        return [Finding("WARN", path, None, "file-size", f"{count} lines (target ≤ {SOFT_LIMIT})")]
    return []


EXCEPT_HEADER = re.compile(r"^\s*except\b[^#]*:\s*(#.*)?$")
PASS_ONLY = re.compile(r"^\s*pass\s*(#.*)?$")


def _adjacent(first: int | None, second: int | None) -> bool:
    """Both lines must carry positions and be consecutive in the changed file."""
    return first is not None and second is not None and second == first + 1


def check_except_pass_block(path: str, added: list[tuple[int | None, str]]) -> list[Finding]:
    """The usual formatted swallow: `except ...:` followed by an indented `pass` on the next line."""
    findings = []
    for (line_no, text), (next_no, next_text) in zip(added, added[1:]):
        if EXCEPT_HEADER.match(text) and PASS_ONLY.match(next_text) and _adjacent(line_no, next_no):
            findings.append(Finding("FAIL", path, line_no, "except-pass",
                                    "swallowed exception (`except ...:` + `pass`)"))
    return findings


def check_added_lines(path: str, added: list[tuple[int | None, str]]) -> list[Finding]:
    ext = extension_of(path)
    findings = []
    for line_no, text in added:
        for rule in RULES:
            if rule.extensions is not None and ext not in rule.extensions:
                continue
            if rule.pattern.search(text):
                findings.append(Finding(rule.level, path, line_no, rule.name, rule.message))
    if ext in PY_EXT:
        findings += check_except_pass_block(path, added)
    return findings
