#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON_BIN="$(command -v python3 || true)"
if [[ -z "$PYTHON_BIN" ]]; then
  echo "ERROR: python3 is required" >&2
  exit 2
fi
"$PYTHON_BIN" scripts/ecosystem_supervisor.py doctor
"$PYTHON_BIN" scripts/ecosystem_supervisor.py audit-all --output "$HOME/.akela-manager/reports/ecosystem-audit.json"
