#!/usr/bin/env python3
"""Secret-conscious, offline-first helpers for an AI engineering ecosystem.

This tool is deliberately a planner and validator, not an autonomous executor.
It never deploys, publishes, calls Telegram, reads environment-variable values,
or executes project code unless --run-tests is explicitly supplied.
Python 3.11+; standard library only.
"""
from __future__ import annotations

import argparse
import ast
import collections
import datetime as dt
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

VERSION = "1.0.0"
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".mypy_cache", "dist", "build", "site-packages"}
MAX_FILE_BYTES = 2_000_000
TEXT_EXTS = {".py", ".sh", ".bash", ".js", ".mjs", ".cjs", ".ts", ".json", ".toml", ".md", ".yml", ".yaml", ".ini", ".cfg", ".txt"}
SENSITIVE_EXACT = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519", "memory.json", "usage.json", "import_memory.txt"}
SENSITIVE_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".keystore"}
SENSITIVE_PARTS = ("secret", "credential", "token", "private-key", "private_key", "oauth")
SECRET_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PRIVATE_KEY_BLOCK", re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")),
    ("GITHUB_TOKEN", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("AWS_ACCESS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GOOGLE_API_KEY", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("TELEGRAM_BOT_TOKEN", re.compile(r"\b\d{8,}:[A-Za-z0-9_-]{30,}\b")),
    ("OPENAI_STYLE_SECRET", re.compile(r"\bsk-[A-Za-z0-9_-]{30,}\b")),
    ("GENERIC_SECRET_ASSIGNMENT", re.compile(r"(?i)^\s*(?:export\s+)?(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[:=]\s*[\"\']?([A-Za-z0-9_./+=-]{24,})")),
)


def _is_sensitive_name(path: Path) -> bool:
    name = path.name.lower()
    if name in SENSITIVE_EXACT or name.endswith(tuple(SENSITIVE_SUFFIXES)):
        return True
    if name.startswith(".env.") and name not in {".env.example", ".env.sample", ".env.template"}:
        return True
    return any(part in name for part in SENSITIVE_PARTS)


def _iter_files(root: Path):
    for path in sorted(root.rglob("*")):
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.is_symlink() or not path.is_file():
            continue
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                continue
        except OSError:
            continue
        yield path


def _redact(value: str) -> str:
    # Redact every credential family detected by the static scanner before
    # task text or report details can be copied into generated output.
    value = re.sub(
        r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----.*?-----END (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
        "[REDACTED PRIVATE KEY]",
        value,
        flags=re.DOTALL,
    )
    value = re.sub(
        r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|AKIA[0-9A-Z]{16}|\d{8,}:[A-Za-z0-9_-]{20,})\b",
        "[REDACTED]",
        value,
    )
    value = re.sub(
        r"""(?i)((?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[:=]\s*)["']?([A-Za-z0-9_./+=-]{12,})""",
        lambda match: match.group(1) + "[REDACTED]",
        value,
    )
    return value

def audit_project(root_arg: str, run_tests: bool = False) -> dict[str, Any]:
    root = Path(root_arg).expanduser().resolve()
    if not root.is_dir():
        raise ValueError("project root is not a directory")
    files = list(_iter_files(root))
    ext_counts: collections.Counter[str] = collections.Counter()
    checks: list[dict[str, str]] = []
    findings: list[dict[str, Any]] = []
    sensitive_count = 0
    parse_count = 0
    parse_failures = 0

    for path in files:
        rel = path.relative_to(root).as_posix()
        ext_counts[path.suffix.lower() or "[no extension]"] += 1
        if _is_sensitive_name(path):
            sensitive_count += 1
            findings.append({"severity": "REVIEW", "file": rel, "rule": "SENSITIVE_FILENAME", "line": None})
            # Never open files whose names indicate that they may contain secrets or private state.
            continue
        if path.suffix.lower() not in TEXT_EXTS:
            continue
        try:
            raw = path.read_bytes()
        except OSError:
            findings.append({"severity": "WARN", "file": rel, "rule": "FILE_UNREADABLE", "line": None})
            continue
        if b"\x00" in raw[:8192]:
            continue
        text = raw.decode("utf-8", errors="replace")
        for line_no, line in enumerate(text.splitlines(), 1):
            for rule, pattern in SECRET_RULES:
                match = pattern.search(line)
                if not match:
                    continue
                # This exact, obviously synthetic token is deliberately used by repository tests.
                # Suppress it only in test-named files; the same value in application code remains an alert.
                known_test_fixture = (
                    rule == "GITHUB_TOKEN"
                    and (path.name.lower().startswith("test_") or "tests" in path.parts)
                    and match.group(0) == ("ghp_" + "abcdefghijklmnopqrstuvwxyz123456")
                )
                if known_test_fixture:
                    continue
                findings.append({"severity": "HIGH", "file": rel, "rule": rule, "line": line_no})
        suffix = path.suffix.lower()
        if suffix == ".py":
            parse_count += 1
            try:
                ast.parse(text, filename=rel)
            except SyntaxError as exc:
                parse_failures += 1
                findings.append({"severity": "HIGH", "file": rel, "rule": "PYTHON_SYNTAX", "line": exc.lineno})
        elif suffix == ".json":
            parse_count += 1
            try:
                json.loads(text)
            except json.JSONDecodeError as exc:
                parse_failures += 1
                findings.append({"severity": "HIGH", "file": rel, "rule": "JSON_SYNTAX", "line": exc.lineno})
        elif suffix == ".toml" and path.name == "pyproject.toml":
            parse_count += 1
            try:
                tomllib.loads(text)
            except tomllib.TOMLDecodeError:
                parse_failures += 1
                findings.append({"severity": "HIGH", "file": rel, "rule": "TOML_SYNTAX", "line": None})

    # Syntax-only checks: bash -n and node --check do not run project scripts.
    shell_files = [p for p in files if p.suffix.lower() in {".sh", ".bash"} and not _is_sensitive_name(p)]
    js_files = [p for p in files if p.suffix.lower() in {".js", ".mjs", ".cjs"} and not _is_sensitive_name(p)]
    if shell_files and shutil.which("bash"):
        for path in shell_files:
            proc = subprocess.run(["bash", "-n", str(path)], cwd=root, capture_output=True, text=True, timeout=10)
            if proc.returncode:
                findings.append({"severity": "HIGH", "file": path.relative_to(root).as_posix(), "rule": "SHELL_SYNTAX", "line": None})
        checks.append({"name": "shell_syntax", "status": "PASS" if not any(x["rule"] == "SHELL_SYNTAX" for x in findings) else "FAIL"})
    elif shell_files:
        checks.append({"name": "shell_syntax", "status": "NOT_CONFIGURED"})
    if js_files and shutil.which("node"):
        for path in js_files:
            proc = subprocess.run(["node", "--check", str(path)], cwd=root, capture_output=True, text=True, timeout=10)
            if proc.returncode:
                findings.append({"severity": "HIGH", "file": path.relative_to(root).as_posix(), "rule": "JAVASCRIPT_SYNTAX", "line": None})
        checks.append({"name": "javascript_syntax", "status": "PASS" if not any(x["rule"] == "JAVASCRIPT_SYNTAX" for x in findings) else "FAIL"})
    elif js_files:
        checks.append({"name": "javascript_syntax", "status": "NOT_CONFIGURED"})

    checks.insert(0, {"name": "python_json_toml_parse", "status": "PASS" if parse_failures == 0 else "FAIL", "files_checked": str(parse_count)})
    checks.append({"name": "sensitive_filenames", "status": "REVIEW" if sensitive_count else "PASS", "count": str(sensitive_count)})
    checks.append({"name": "project_tests", "status": "NOT_RUN"})
    if run_tests:
        test_dir = root / "tests"
        if not test_dir.is_dir():
            checks[-1] = {"name": "project_tests", "status": "NOT_CONFIGURED"}
        else:
            # Explicit opt-in: tests are arbitrary project code and may have side effects.
            env = {"PATH": os.environ.get("PATH", ""), "HOME": str(Path.home()), "PYTHONDONTWRITEBYTECODE": "1"}
            proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=root, env=env, capture_output=True, text=True, timeout=120)
            checks[-1] = {"name": "project_tests", "status": "PASS" if proc.returncode == 0 else "FAIL", "exit_code": str(proc.returncode)}
    high = sum(1 for item in findings if item["severity"] == "HIGH")
    status = "FAIL" if high else ("REVIEW" if sensitive_count else "PASS")
    return {
        "schema_version": 1,
        "tool_version": VERSION,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "project": root.name,
        "mode": "AUDIT_WITH_TESTS_OPT_IN" if run_tests else "STATIC_AUDIT_ONLY",
        "status": status,
        "file_count": len(files),
        "extensions": dict(sorted(ext_counts.items())),
        "checks": checks,
        "findings": findings,
        "summary": {"high": high, "review": sensitive_count, "syntax_files": parse_count},
        "limitations": ["No environment-variable values are read.", "Sensitive-named files are not opened.", "Static syntax checks are not a full security audit.", "Project tests execute only with explicit --run-tests."],
    }


ROLE_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("security_auditor", ("secret", "token", "credential", "security", "permission", "privacy", "auth")),
    ("release_manager", ("deploy", "release", "rollback", "production", "render")),
    ("test_engineer", ("test", "regression", "quality", "ci", "failing", "bug")),
    ("operations_monitor", ("monitor", "health", "uptime", "logs", "render", "telegram", "netlify")),
    ("documentation_analyst", ("readme", "docs", "document", "guide", "report")),
    ("integrations_engineer", ("telegram", "youtube", "instagram", "facebook", "api", "webhook")),
    ("software_engineer", ("code", "build", "implement", "feature", "fix", "refactor", "script")),
)


def route_task(task: str) -> dict[str, Any]:
    if not task.strip():
        raise ValueError("task description must not be empty")
    low = task.lower()
    selected = [role for role, terms in ROLE_RULES if any(term in low for term in terms)]
    if not selected:
        selected = ["planning_coordinator"]
    if "software_engineer" in selected and "test_engineer" not in selected:
        selected.append("test_engineer")
    if "release_manager" in selected and "security_auditor" not in selected:
        selected.append("security_auditor")
    return {
        "schema_version": 1,
        "mode": "PLAN_ONLY",
        "task": _redact(task[:500]),
        "selected_roles": selected,
        "plan": [
            "Clarify acceptance criteria and inspect only the named project scope.",
            "Create an isolated branch and a reversible change plan.",
            "Implement the smallest scoped change with tests.",
            "Run independent quality and security review.",
            "Open a pull request; require owner approval before merge or deployment.",
        ],
        "approval_gates": ["private_repository_write", "merge", "production_deploy", "external_publish", "payment_or_purchase"],
        "execution_started": False,
    }


def _status_counts(checks: list[dict[str, Any]]) -> dict[str, int]:
    counts: collections.Counter[str] = collections.Counter(str(x.get("status", "UNKNOWN")).upper() for x in checks)
    return dict(counts)


def format_telegram_report(data: dict[str, Any]) -> str:
    project = _redact(str(data.get("project", "Ecosystem")))[:60]
    checks = data.get("checks", [])
    if not isinstance(checks, list):
        raise ValueError("checks must be an array")
    counts = _status_counts(checks)
    overall = str(data.get("status", "UNKNOWN")).upper()
    lines = [f"Akela report: {project}", f"Overall: {overall}", ""]
    for item in checks[:25]:
        name = _redact(str(item.get("name", "check")))[:60]
        status = str(item.get("status", "UNKNOWN")).upper()[:20]
        detail = _redact(str(item.get("detail", "")))[:160]
        lines.append(f"{status} — {name}" + (f": {detail}" if detail else ""))
    lines.extend(["", "Counts: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))])
    lines.append("Note: generated report only; no Telegram message was sent.")
    return "\n".join(lines)[:3500]


def deployment_readiness(manifest: dict[str, Any]) -> dict[str, Any]:
    required = ("git_clean", "backup_verified", "tests_passed", "security_scan_passed", "owner_approved")
    missing = [key for key in required if manifest.get(key) is not True]
    rollback = str(manifest.get("rollback_plan", "")).strip()
    if not rollback:
        missing.append("rollback_plan")
    commit = str(manifest.get("commit_sha", ""))
    if not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
        missing.append("valid_commit_sha")
    return {
        "status": "READY_FOR_HUMAN_DEPLOY_STEP" if not missing else "BLOCKED",
        "missing_gates": missing,
        "deploy_executed": False,
        "message": "All declared gates are present; this tool never deploys." if not missing else "Deployment blocked until every gate is independently verified.",
    }


def build_dashboard(data: dict[str, Any], destination: str) -> Path:
    checks = data.get("checks", [])
    project = html.escape(_redact(str(data.get("project", "Ecosystem")))[:100])
    status = html.escape(str(data.get("status", "UNKNOWN"))[:40])
    rows = []
    for item in checks[:100]:
        name = html.escape(_redact(str(item.get("name", "check")))[:100])
        state = html.escape(str(item.get("status", "UNKNOWN"))[:30])
        detail = html.escape(_redact(str(item.get("detail", "")))[:200])
        rows.append(f"<tr><td>{name}</td><td>{state}</td><td>{detail}</td></tr>")
    stamp = html.escape(str(data.get("generated_at", "not supplied"))[:80])
    page = """<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Akela Status</title><style>body{font:16px system-ui;max-width:960px;margin:2rem auto;padding:0 1rem;color:#17202a}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:.65rem;text-align:left}code{overflow-wrap:anywhere}</style><h1>""" + project + "</h1><p>Overall: <strong>" + status + "</strong></p><p>Generated: <code>" + stamp + "</code></p><table><thead><tr><th>Check</th><th>Status</th><th>Detail</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table><p>Static status view. No live polling, credentials, or production writes.</p></html>"
    out = Path(destination).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    try:
        os.chmod(out, 0o600)
    except OSError:
        pass
    return out


def _load_json(path: str) -> dict[str, Any]:
    value = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON root must be an object")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit", help="static project audit; does not execute source")
    audit.add_argument("root", nargs="?", default=".")
    audit.add_argument("--run-tests", action="store_true", help="explicitly execute tests/ (may have side effects)")
    route = sub.add_parser("route", help="route a task into a plan; no agents are executed")
    route.add_argument("task", nargs="+")
    report = sub.add_parser("telegram-report", help="format a JSON report; does not send Telegram")
    report.add_argument("json_file")
    gate = sub.add_parser("deploy-check", help="validate a release manifest; never deploys")
    gate.add_argument("json_file")
    dashboard = sub.add_parser("dashboard", help="generate a static HTML status view")
    dashboard.add_argument("json_file")
    dashboard.add_argument("--output", default="akela-status.html")
    args = parser.parse_args(argv)
    try:
        if args.command == "audit":
            result = audit_project(args.root, args.run_tests)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 1 if result["status"] == "FAIL" else 0
        if args.command == "route":
            print(json.dumps(route_task(" ".join(args.task)), indent=2, ensure_ascii=False))
            return 0
        if args.command == "telegram-report":
            print(format_telegram_report(_load_json(args.json_file)))
            return 0
        if args.command == "deploy-check":
            result = deployment_readiness(_load_json(args.json_file))
            print(json.dumps(result, indent=2))
            return 0 if result["status"] == "READY_FOR_HUMAN_DEPLOY_STEP" else 1
        if args.command == "dashboard":
            print(str(build_dashboard(_load_json(args.json_file), args.output)))
            return 0
    except (OSError, ValueError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
        print(f"ERROR: {_redact(str(exc))}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
