# Contributing

Contributions must remain generic, reproducible, and safe for a public repository.

## Requirements

- Use synthetic data and deterministic local tests.
- Keep utilities dependency-light and document supported runtimes.
- Do not include private repository source, secrets, personal data, production logs, or internal endpoints.
- Do not add automatic GitHub Actions triggers.
- Do not add deployment, production mutation, or external network behavior without explicit review.
- Explain each utility's purpose, inputs, outputs, and failure modes.

## Before opening a pull request

- [ ] Review the complete diff for credentials and sensitive data.
- [ ] Confirm all fixtures are synthetic.
- [ ] Run the documented local checks.
- [ ] Confirm no automatic workflow trigger was introduced.
- [ ] Confirm no private application code was copied.
