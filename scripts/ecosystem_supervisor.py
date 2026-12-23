#!/usr/bin/env python3
"""Offline project inventory and batch auditor for Termux.

Read-only by default. Does not inspect environment values, open sensitive-named
files, execute project code, access networks, message Telegram, or deploy.
Requires Python 3.11+ and scripts/ecosystem_foundation.py beside this module.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts.ecosystem_foundation import audit_project

DEFAULT_PROJECTS = (
    ("akela-manager", "akela-manager"),
    ("aw-daily", "aw-daily"),
    ("Udaan-ai", "Udaan-ai"),
    ("AutoWatch", "AutoWatch"),
)
TOOL_NAMES = ("python3", "git", "gh", "bash", "node", "jq")


def parse_project_spec(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise ValueError("project must use NAME=PATH format")
    name, raw_path = value.split("=", 1)
    name, raw_path = name.strip(), raw_path.strip()
    if not name or not raw_path:
        raise ValueError("project name and path must not be empty")
    return name, Path(raw_path).expanduser().resolve()


def _tracked_sensitive_paths(path: Path) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(path), "ls-files", "-z"],
        capture_output=True, timeout=5,
    )
    if result.returncode != 0:
        return []
    tracked = result.stdout.decode("utf-8", errors="replace").split("\x00")
    sensitive_names = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519", "memory.json", "usage.json", "import_memory.txt"}
    sensitive_suffixes = (".pem", ".key", ".p12", ".pfx", ".keystore")
    sensitive_terms = ("secret", "credential", "token", "private-key", "private_key", "oauth")
    found = []
    for item in tracked:
        if not item:
            continue
        name = Path(item).name.lower()
        if name in sensitive_names or name.endswith(sensitive_suffixes) or any(term in name for term in sensitive_terms):
            found.append(item)
    return sorted(found)


def _git_snapshot(path: Path) -> dict[str, Any]:
    if shutil.which("git") is None:
        return {"status": "NOT_CONFIGURED"}
    probe = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "--is-inside-work-tree"],
        capture_output=True, text=True, timeout=5,
    )
    if probe.returncode != 0 or probe.stdout.strip() != "true":
        return {"status": "NOT_A_GIT_REPOSITORY"}
    branch = subprocess.run(
        ["git", "-C", str(path), "branch", "--show-current"],
        capture_output=True, text=True, timeout=5,
    )
    dirty = subprocess.run(
        ["git", "-C", str(path), "status", "--porcelain=v1", "--untracked-files=no"],
        capture_output=True, text=True, timeout=5,
    )
    sensitive = _tracked_sensitive_paths(path)
    if branch.returncode or dirty.returncode:
        return {"status": "ERROR"}
    return {
        "status": "PASS",
        "branch": branch.stdout.strip() or "DETACHED",
        "tracked_worktree_changes": sum(1 for line in dirty.stdout.splitlines() if line.strip()),
        "tracked_sensitive_paths": sensitive,
    }


def doctor(home: Path | None = None) -> dict[str, Any]:
    home = (home or Path.home()).expanduser().resolve()
    projects = []
    for name, folder in DEFAULT_PROJECTS:
        path = (home / folder).resolve()
        if not path.is_dir():
            projects.append({"name": name, "status": "NOT_FOUND"})
            continue
        projects.append({
            "name": name,
            "status": "FOUND",
            "git": _git_snapshot(path),
        })
    tools = {name: ("AVAILABLE" if shutil.which(name) else "NOT_CONFIGURED") for name in TOOL_NAMES}
    return {
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "mode": "READ_ONLY_LOCAL_DOCTOR",
        "home": str(home),
        "tools": tools,
        "projects": projects,
        "network_access": False,
        "environment_values_read": False,
        "git_remote_urls_read": False,
        "project_code_executed": False,
    }


def _aggregate_status(statuses: list[str]) -> str:
    if any(s == "FAIL" for s in statuses):
        return "FAIL"
    if any(s in {"REVIEW", "DEGRADED"} for s in statuses):
        return "REVIEW"
    if any(s in {"NOT_FOUND", "ERROR", "NOT_CONFIGURED"} for s in statuses):
        return "PARTIAL"
    return "PASS"


def audit_many(projects: list[tuple[str, Path]]) -> dict[str, Any]:
    results = []
    for name, path in projects:
        if not path.is_dir():
            results.append({"name": name, "path": str(path), "status": "NOT_FOUND", "report": None})
            continue
        try:
            report = audit_project(str(path), run_tests=False)
            results.append({"name": name, "path": str(path), "status": report["status"], "report": report})
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            # Do not copy exception text; it can include sensitive file paths or process output.
            results.append({"name": name, "path": str(path), "status": "ERROR", "error_type": type(exc).__name__, "report": None})
    status = _aggregate_status([item["status"] for item in results])
    return {
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "mode": "STATIC_MULTI_PROJECT_AUDIT",
        "status": status,
        "projects": results,
        "summary": {
            "total": len(results),
            "found": sum(1 for x in results if x["status"] not in {"NOT_FOUND", "ERROR"}),
            "not_found": sum(1 for x in results if x["status"] == "NOT_FOUND"),
            "fail": sum(1 for x in results if x["status"] == "FAIL"),
            "review": sum(1 for x in results if x["status"] == "REVIEW"),
            "pass": sum(1 for x in results if x["status"] == "PASS"),
        },
        "safety": {
            "environment_values_read": False,
            "sensitive_named_files_opened": False,
            "project_tests_run": False,
            "network_access": False,
            "writes_to_project_folders": False,
        },
    }


def write_json_private(data: dict[str, Any], output: Path) -> Path:
    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(output.suffix + ".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        os.chmod(temp, 0o600)
    except OSError:
        pass
    temp.replace(output)
    try:
        os.chmod(output, 0o600)
    except OSError:
        pass
    return output


def validate_report_destination(output: Path, projects: list[tuple[str, Path]]) -> Path:
    destination = output.expanduser().resolve()
    for name, project_root in projects:
        root = project_root.expanduser().resolve()
        try:
            destination.relative_to(root)
        except ValueError:
            continue
        raise ValueError(f"report destination must remain outside project folder: {name}")
    return destination


def _default_projects(home: Path) -> list[tuple[str, Path]]:
    return [(name, (home / folder).resolve()) for name, folder in DEFAULT_PROJECTS]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="check local tools, project folders and Git status (read-only)")
    audit = sub.add_parser("audit-all", help="static audit known or explicitly named local projects")
    audit.add_argument("--project", action="append", default=[], help="repeat NAME=PATH; defaults to known project folders")
    audit.add_argument("--output", type=Path, help="optional private JSON report path")
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            result = doctor()
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        specs = [parse_project_spec(item) for item in args.project] if args.project else _default_projects(Path.home())
        result = audit_many(specs)
        if args.output:
            safe_output = validate_report_destination(args.output, specs)
            print(f"REPORT_SAVED={write_json_private(result, safe_output)}")
            print(f"REPORT_SAVED={write_json_private(result, args.output)}")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 1 if result["status"] in {"FAIL", "REVIEW", "PARTIAL"} else 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"ERROR: {type(exc).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
