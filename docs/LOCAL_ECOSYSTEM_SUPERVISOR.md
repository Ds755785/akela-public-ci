# Local Ecosystem Supervisor

Phone-first, offline-only local health and source inventory.

## Commands

```bash
python3 scripts/ecosystem_supervisor.py doctor
python3 scripts/ecosystem_supervisor.py audit-all
python3 scripts/ecosystem_supervisor.py audit-all --output "$HOME/.akela-manager/reports/ecosystem-audit.json"
bash scripts/run_akela_supervisor.sh
```

The default exact, case-sensitive folders are `~/akela-manager`, `~/aw-daily`, `~/Udaan-ai`, and `~/AutoWatch`. A missing folder is reported as NOT_FOUND. Override with repeatable `--project NAME=PATH` options.

The doctor checks installed local tools and, when a project is a Git checkout, reports its branch and count of tracked worktree changes. It does not read Git remotes or environment values.

The batch auditor runs static checks only. It never executes project tests, opens sensitive-named files, accesses the network, sends Telegram messages, deploys, or writes inside project folders. JSON reports written with `--output` are created with restrictive permissions where supported.

This is a local convenience/reporting layer. It is not a background worker or 24/7 monitor.
