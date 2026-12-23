# Repository Admin Hardening

This document records recommended GitHub repository settings. These are repository-host settings, not files; committing this guide does not enable them.

## Recommended `main` protection

Enable a branch ruleset or branch protection rule targeting `main` with:

- Require pull requests before merging.
- Require at least one approving review when collaborators are available.
- Require review from Code Owners.
- Dismiss stale approvals when new commits are pushed.
- Require conversation resolution.
- Block force pushes and branch deletion.
- Do not add a required status check for the manual-only workflow: it does not run automatically on pull requests.

Keep administrator bypass disabled where practical. Apply settings with the repository owner's judgment so the owner does not lock themselves out.

## Current verified limitation

The GitHub integration used for this setup could write repository files but did not have permission to read branch-protection configuration (GitHub returned HTTP 403). Therefore, branch protection is **not verified** and must not be assumed active. No attempt was made to change repository settings.

## Workflow safety

The committed workflow is manual-only. Do not add push, pull-request, or schedule triggers without reviewing Actions cost, public visibility, permissions, and the security implications of untrusted code.
