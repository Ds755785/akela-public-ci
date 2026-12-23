# Security Policy

## Scope

This repository is public and must contain only generic, sanitized CI utilities and documentation. It must not contain production credentials, private application code, customer data, personal data, or operational secrets.

## Reporting a concern

Report suspected sensitive content privately to the repository owner. Include the file path and commit reference, but do not repeat or test the suspected value in an issue or public discussion.

## Secret handling

- Never store credentials in source files, examples, fixtures, issues, or pull-request descriptions.
- Use explicit placeholders such as `REPLACE_WITH_TEST_VALUE`.
- Never use real production tokens in tests.
- If a credential may have been exposed, its owner must revoke or rotate it. Deleting the file alone is not sufficient.
- Scanner output must not echo matched values.

## Workflow safety

Future workflows must use least-privilege permissions, avoid privileged execution of untrusted code, pin third-party actions to reviewed immutable references where practical, and remain disabled or manual-only until separately approved.
