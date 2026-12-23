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

The doctor checks installed local tools and, when a project is a Git checkout, reports its branch, count of tracked worktree changes, and names of sensitive files recorded in the Git index. It uses `git ls-files` for names only; it never opens those files or reads Git remotes/environment values.

The batch auditor runs static checks only. It never executes project tests, opens sensitive-named files, accesses the network, sends Telegram messages, deploys, or writes inside project folders. JSON reports written with `--output` are created with restrictive permissions where supported.

This is a local convenience/reporting layer. It is not a background worker or 24/7 monitor.

## One-command refresh and verification

Run `bash scripts/termux_refresh_and_verify.sh` from this checkout. It checks that the current branch is exactly `feat/ecosystem-foundation-tools` and the checkout is clean, then fast-forwards only this public-tools repository. It runs the full unit-test suite, Python compilation, public safety scan, local doctor, and static batch audit. The private JSON report is written to `~/.akela-manager/reports/ecosystem-audit.json`. A project audit may report REVIEW or PARTIAL without failing the underlying tool verification. No private project folder is changed, no GitHub push occurs, and no Actions workflow is dispatched.
