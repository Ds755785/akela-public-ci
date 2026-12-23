# Public CI Architecture

## Purpose

The public repository is a shared home for generic checks and examples. It is not the production orchestrator and does not own credentials or deployment authority.

## Separation model

1. Private application repositories remain the source of truth for their own code.
2. This repository may contain independently authored generic utilities and public standards.
3. Cross-repository reuse must not require copying private source into this repository.
4. Any future integration must be explicitly configured by the owner of each participating repository.

## Trust boundaries

- Public contributors and pull requests are untrusted input.
- Public jobs must not receive production secrets.
- Public examples must use synthetic fixtures.
- A public workflow must never write to a private production repository by default.
- The only active workflow is manual dispatch; it has no push, pull-request, or schedule trigger.

## Validation layers

Local validation starts with the Python safety scanner and standard-library unit tests. Additional language-specific checks can be added later as standalone tools, without enabling automatic Actions runs.
