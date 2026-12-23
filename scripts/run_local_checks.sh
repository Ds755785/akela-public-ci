#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "== Python unit tests =="
python3 -m unittest discover -s tests -v

echo
echo "== Public safety scan =="
python3 scripts/public_safety_scan.py .
