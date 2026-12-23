# Akela Public CI

A public, sanitized repository for reusable CI standards, standalone validation utilities, and synthetic test-harness examples.

This repository is deliberately separate from the private Akela ecosystem repositories. Its purpose is to share generic engineering checks without exposing proprietary application code, credentials, production data, or internal operations.

## Safety boundary

- Keep private application source in its original private repository.
- Never commit API keys, access tokens, passwords, private keys, cookies, database URLs, personal data, or production exports.
- Use synthetic fixtures and obvious placeholders only.
- Do not add real Telegram, YouTube, Meta, Render, or other production integrations.
- Do not copy private repository workflows or scripts wholesale. Re-author only generic patterns after reviewing them for sensitive context.
- Do not use this repository as a way to bypass private-repository access controls.

## Repository layout

| Path | Purpose |
|---|---|
| `docs/` | Architecture, security boundary, and workflow policy |
| `scripts/` | Standalone, dependency-light validation utilities |
| `tests/` | Local unit tests using synthetic inputs |
| `examples/` | Future generic examples; no production configuration |

## Current execution policy

The only active workflow is `.github/workflows/manual-public-ci.yml`. It uses `workflow_dispatch` only, so commits and pull requests do not start jobs automatically. It runs offline unit tests and the public safety scanner with read-only repository permissions. It has no secrets, deployment steps, or cross-repository access.

## Run all local checks

Requires Python 3.11 or newer for all repository utilities.

```bash
bash scripts/run_local_checks.sh
```

See [Local Validation Usage](docs/USAGE.md) for individual commands and exit codes.

The scanner reports file path, line number, and rule identifier only. It does not print matched values.

## Local ecosystem supervisor

See [Local Ecosystem Supervisor](docs/LOCAL_ECOSYSTEM_SUPERVISOR.md). It adds a local read-only doctor and one-command batch audit for `~/akela-manager`, `~/aw-daily`, `~/Udaan-ai`, and exact case-sensitive `~/AutoWatch`. Missing folders are reported explicitly; no project code or tests are executed.

```bash
python3 scripts/ecosystem_supervisor.py doctor
python3 scripts/ecosystem_supervisor.py audit-all --output "$HOME/.akela-manager/reports/ecosystem-audit.json"
bash scripts/run_akela_supervisor.sh
bash scripts/termux_refresh_and_verify.sh
```

## Ecosystem foundation tools

See [Ecosystem Foundation](docs/ECOSYSTEM_FOUNDATION.md) for the offline project auditor, syntax quality gates, specialist task planner, Telegram-safe report formatter, static dashboard generator, and release preflight. These tools are plan/validation only: they do not start AI agents, send messages, poll private services, or deploy.

Quick examples (Python 3.11+):

    python3 scripts/ecosystem_foundation.py audit ~/akela-manager
    python3 scripts/ecosystem_foundation.py route "Fix deployment and add regression tests"
    python3 scripts/ecosystem_foundation.py telegram-report status.json
    python3 scripts/ecosystem_foundation.py dashboard status.json --output reports/status.html

The audit skips files whose names indicate secrets/private state. Project tests execute only when the explicit --run-tests flag is supplied.

## Repository administration

Recommended `main` branch protection and its current verification limitation are documented in [Admin Hardening](docs/ADMIN_HARDENING.md). The `CODEOWNERS` file routes proposed changes to the repository owner, but does not itself enforce required reviews.

## Contribution checklist

- [ ] No credentials, personal data, or production exports.
- [ ] No private application source or internal endpoint details.
- [ ] Tests use synthetic data and need no network access.
- [ ] No automatic workflow trigger has been introduced.
- [ ] No deployment or production-write behavior has been added.
- [ ] Documentation explains the purpose and limits of each utility.

## License

No license has been granted. All rights remain with their respective owners unless a license is added.
