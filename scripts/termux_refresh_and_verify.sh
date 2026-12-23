#!/usr/bin/env bash
umask 077
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
EXPECTED_BRANCH="feat/ecosystem-foundation-tools"
cd "$ROOT" || exit 2

branch="$(git branch --show-current 2>/dev/null || true)"
if [[ "$branch" != "$EXPECTED_BRANCH" ]]; then
  echo "BLOCKED: expected branch $EXPECTED_BRANCH; found $branch."
  exit 2
fi

if [[ -n "$(git status --porcelain 2>/dev/null)" ]]; then
  echo "BLOCKED: foundation checkout has local changes. Commit or back them up before refresh."
  exit 2
fi

echo "== Refresh public foundation branch =="
if ! git pull --ff-only origin "$EXPECTED_BRANCH"; then
  echo "REFRESH=FAIL"
  exit 1
fi

overall=0
run_check() {
  label="$1"
  shift
  echo
  echo "== $label =="
  if "$@"; then
    echo "$label=PASS"
  else
    code=$?
    echo "$label=FAIL (exit $code)"
    overall=1
  fi
}

run_check UNIT_TESTS python3 -m unittest discover -s tests -v
run_check PYTHON_COMPILE python3 -m py_compile scripts/*.py
run_check SHELL_SYNTAX bash -n scripts/run_akela_supervisor.sh scripts/termux_refresh_and_verify.sh
run_check PUBLIC_SAFETY_SCAN python3 scripts/public_safety_scan.py .
run_check LOCAL_DOCTOR python3 scripts/ecosystem_supervisor.py doctor

echo
echo "== Static multi-project audit =="
mkdir -p "$HOME/.akela-manager/reports"
if python3 scripts/ecosystem_supervisor.py audit-all --output "$HOME/.akela-manager/reports/ecosystem-audit.json"; then
  echo "PROJECT_AUDIT=PASS"
else
  code=$?
  echo "PROJECT_AUDIT=FINDINGS (exit $code); inspect the private JSON report."
fi

echo
if [[ "$overall" -eq 0 ]]; then
  echo "FOUNDATION_VERIFICATION=PASS"
else
  echo "FOUNDATION_VERIFICATION=FAIL"
fi
echo "REPORT=$HOME/.akela-manager/reports/ecosystem-audit.json"
exit "$overall"
