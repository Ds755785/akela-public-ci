# Workflow Policy

No workflow files are currently enabled.

Before adding any workflow, document and review:

- **Trigger:** prefer manual dispatch; do not add push, pull-request, or schedule triggers by default.
- **Permissions:** set the minimum required `GITHUB_TOKEN` permissions explicitly.
- **Secrets:** do not expose production secrets to public jobs or untrusted pull-request code.
- **Third-party actions:** review their source and pin to a full commit SHA where practical.
- **Artifacts:** never upload secrets, private source bundles, logs containing personal data, or production exports.
- **Network:** avoid unnecessary external network access.
- **Cost:** estimate expected runtime and frequency before activation.
- **Writes:** no deployment, release, issue mutation, or private-repository write access by default.

A workflow is not approved merely because its YAML is syntactically valid. Activation requires a separate review and owner approval.
