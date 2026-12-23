# Integration and Billing Boundary

## Safe reuse

This repository can host generic, independently authored utilities and public engineering guidance. A private project may adopt a utility by reviewing and copying the minimal required generic file into its own repository. Do not copy proprietary code, private configuration, real logs, secrets, or personal data into this public repository.

## Reusable workflow billing

A reusable workflow hosted in a public repository does not make a job launched by a private caller free. Runner selection and billing are determined in the context of the caller workflow/repository. Do not treat a public reusable workflow as a way to bypass private-repository Actions limits.

A workflow that is itself run in a public repository may qualify for GitHub's public-repository standard runner policy, subject to GitHub's current terms and runner restrictions. Verify current official billing documentation before relying on cost assumptions.

## Permissions

Any future cross-repository integration must be opt-in and use a narrowly scoped credential. Never place a private repository token in a public workflow, public issue, public example, or repository file. No cross-repository credentials or write integrations are configured here.
