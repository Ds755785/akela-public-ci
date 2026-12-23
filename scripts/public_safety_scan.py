#!/usr/bin/env python3
"""Scan a directory for common accidental credential disclosures.

The scanner is a best-effort guardrail, not a substitute for human review.
It prints locations and rule IDs only; matched values are never displayed.
Requires Python 3.10+ and uses only the standard library.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKIP_DIRS = {
    ".git", ".venv", "venv", "__pycache__", "node_modules",
    ".pytest_cache", "dist", "build",
}
MAX_FILE_BYTES = 2_000_000

RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PRIVATE_KEY_BLOCK", re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")),
    ("GITHUB_TOKEN", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("AWS_ACCESS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GOOGLE_API_KEY", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("TELEGRAM_BOT_TOKEN", re.compile(r"\b\d{8,}:[A-Za-z0-9_-]{30,}\b")),
    ("OPENAI_STYLE_SECRET", re.compile(r"\bsk-[A-Za-z0-9_-]{30,}\b")),
    ("GENERIC_SECRET_ASSIGNMENT", re.compile(
        r"""(?i)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)"""
        r"""\s*[:=]\s*["']?([A-Za-z0-9_./+=-]{24,})"""
    )),
)

def is_probably_text(data: bytes) -> bool:
    """Reject binary content without attempting to decode it."""
    return b"\x00" not in data[:8192]


def scan_file(path: Path) -> list[tuple[int, str]]:
    try:
        data = path.read_bytes()
    except OSError:
        return []
    if len(data) > MAX_FILE_BYTES or not is_probably_text(data):
        return []
    text = data.decode("utf-8", errors="replace")
    findings: list[tuple[int, str]] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        for rule_id, pattern in RULES:
            if pattern.search(line):
                findings.append((line_number, rule_id))
    return findings


def iter_files(root: Path):
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.is_symlink():
            continue
        yield path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".", type=Path)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        print("ERROR: scan root is not a directory", file=sys.stderr)
        return 2

    total = 0
    for path in sorted(iter_files(root)):
        for line_number, rule_id in scan_file(path):
            total += 1
            relative = path.relative_to(root)
            print(f"{relative}:{line_number}: {rule_id}")

    if total:
        print(f"FAIL: {total} possible disclosure(s); review files without copying values.")
        return 1
    print("PASS: no configured credential patterns detected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
