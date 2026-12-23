# Ecosystem Foundation v1

This is a generic, offline-first utility layer for the Akela ecosystem. It is independently authored and contains no private repository source, production account IDs, API keys, or live integrations.

## Capabilities

| Phase | Foundation included | Boundary |
|---|---|---|
| Code auditor | Read-only file inventory, Python/JSON/TOML parsing, Bash and Node syntax-only checks, common credential-pattern scan | Does not read files whose names indicate secrets/private state; not a full security audit |
| Quality engine | Deterministic static gates and optional unit-test execution | Tests run only with explicit --run-tests; project test code may have side effects |
| Specialist routing | Keyword-based routing to bounded role categories and a task plan | No LLM, agent process, provider, or code execution is started |
| Telegram command centre | Secret-redacted report formatter | Formats text only; does not send Telegram messages |
| Monitoring/reporting | Normalises supplied JSON check reports into a static dashboard | No live polling, API credentials, or always-on worker |
| Deployment safety | Release manifest gate for clean tree, backup, tests, security scan, owner approval, commit and rollback plan | Never deploys; a human performs the actual release step |
| CEO dashboard | Generates a self-contained static HTML report | No Netlify publish or private data upload |

## Use from a project checkout

    python3 scripts/ecosystem_foundation.py audit ~/akela-manager
    python3 scripts/ecosystem_foundation.py audit ~/aw-daily
    python3 scripts/ecosystem_foundation.py audit ~/Udaan-ai
    python3 scripts/ecosystem_foundation.py route "Fix the Render deployment and add regression tests"

The audit is static by default. To execute a project's test suite, opt in explicitly:

    python3 scripts/ecosystem_foundation.py audit ~/akela-manager --run-tests

This command runs python -m unittest discover -s tests -v inside the selected project. Only use it after reviewing the test code and ensuring the working tree is backed up.

## Report and dashboard

Input JSON format:

    {
      "project": "demo",
      "status": "DEGRADED",
      "generated_at": "2026-12-23T00:00:00Z",
      "checks": [
        {"name": "api_health", "status": "PASS", "detail": "HTTP endpoint reachable"},
        {"name": "database", "status": "NOT_CONFIGURED", "detail": "No database is linked"}
      ]
    }

    python3 scripts/ecosystem_foundation.py telegram-report status.json
    python3 scripts/ecosystem_foundation.py dashboard status.json --output reports/status.html

The Telegram command prints a message draft; it never transmits it. The dashboard is static HTML and must be hosted privately if its report contains non-public operational status.

## Release manifest

The deploy-check command requires these exact booleans to be true: git_clean, backup_verified, tests_passed, security_scan_passed, and owner_approved. It also requires a 40-character commit SHA and a non-empty rollback_plan. Passing returns READY_FOR_HUMAN_DEPLOY_STEP, not a deploy action.

## Verification

    python3 -m unittest discover -s tests -v
    python3 -m py_compile scripts/ecosystem_foundation.py
    python3 scripts/public_safety_scan.py .

Python 3.11+ is required. The tools use the standard library only. Local tests use synthetic fixtures and no external accounts or tokens.
