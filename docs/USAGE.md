# Local Validation Usage

All checks in this repository are designed to run locally with Python 3.10+ and the standard library. They do not require network access, GitHub credentials, or production secrets.

## One-command check

From the repository root:

```bash
bash scripts/run_local_checks.sh
```

## Individual commands

```bash
python3 -m unittest discover -s tests -v
python3 scripts/public_safety_scan.py .
```

## Exit codes

- `0`: check passed.
- `1`: scanner found one or more configured patterns, or a test failed.
- `2`: invalid scanner root or command-line usage error.

## Scanner limitations

The scanner is a best-effort pattern detector. It can miss credentials that do not match configured patterns and can flag harmless test data. It skips binary files and files larger than 2 MB. Always review the full diff and use provider-side secret scanning where available. Never paste a suspected credential into an issue or chat.
