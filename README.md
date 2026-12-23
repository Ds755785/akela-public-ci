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

Requires Python 3.10 or newer.

```bash
bash scripts/run_local_checks.sh
```

See [Local Validation Usage](docs/USAGE.md) for individual commands and exit codes.

The scanner reports file path, line number, and rule identifier only. It does not print matched values.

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
