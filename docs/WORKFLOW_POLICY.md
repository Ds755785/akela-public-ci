# Workflow Policy

One workflow is enabled: `.github/workflows/manual-public-ci.yml`. It is manual-only (`workflow_dispatch`) and does not run on push, pull request, or schedule.

Before adding any workflow, document and review:

- **Trigger:** prefer manual dispatch; do not add push, pull-request, or schedule triggers by default.
- **Permissions:** set the minimum required `GITHUB_TOKEN` permissions explicitly.
- **Secrets:** do not expose production secrets to public jobs or untrusted pull-request code.
- **Third-party actions:** review their source and pin to a full commit SHA where practical.
- **Artifacts:** never upload secrets, private source bundles, logs containing personal data, or production exports.
- **Network:** avoid unnecessary external network access.
- **Cost:** estimate expected runtime and frequency before activation.
- **Writes:** no deployment, release, issue mutation, or private-repository write access by default.

A workflow is not approved merely because its YAML is syntactically valid. Any new trigger, permission, secret, external integration, or production-write capability requires a separate review and owner approval.

## Billing boundary

A public reusable workflow called by a private-repository workflow does **not** move the caller's runner billing into this public repository. GitHub evaluates runner assignment and billing in the caller's context. Only standard GitHub-hosted runner jobs that actually run in a public-repository context are independently free under GitHub's current policy. Do not use a public reusable workflow as a quota-bypass assumption.

Reference: https://docs.github.com/en/actions/concepts/billing-and-usage
