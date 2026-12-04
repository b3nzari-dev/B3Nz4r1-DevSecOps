# CI/CD Pipeline Hardening

## Security objectives

A CI/CD system is a privileged production pathway. Protect its source, workflow
definitions, identities, runners, dependencies, artifacts, and deployment targets.
Assume that a compromised contributor account, dependency, action, or runner may
attempt to obtain credentials or alter release output.

## 1. Protect workflow changes

- Require review for changes to workflow files and deployment configuration.
- Protect the default and release branches with required reviews and status checks.
- Use CODEOWNERS or an equivalent ownership rule for high-impact automation.
- Treat pull-request content, issue text, branch names, and artifacts as untrusted input.
- Never execute untrusted pull-request code in a privileged workflow with write
  permissions or access to secrets.
- Avoid checking out an untrusted head and then running it in a privileged context.

## 2. Apply least privilege

Set workflow and job permissions explicitly. Start with no token permissions and
grant only what each job needs. Separate build, test, publish, and deploy jobs
when their trust levels differ.

Example GitHub Actions baseline:

```yaml
name: CI

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - name: Check out source
        uses: actions/checkout@<REVIEWED_FULL_COMMIT_SHA>
      - name: Run tests
        run: ./scripts/test.sh
```

The action reference is deliberately a placeholder. Replace it with a reviewed,
verified full commit SHA; do not copy an unverified SHA from an example. Add
permissions such as `id-token: write`, `packages: write`, or `contents: write`
only to the specific job that requires them.

## 3. Pin and review third-party actions

- Prefer actions from trusted maintainers with an established maintenance history.
- Pin actions to a full commit SHA rather than a mutable tag.
- Review the pinned revision's source and release notes before upgrading.
- Minimize the number of actions and external scripts in privileged workflows.
- Avoid piping remote scripts directly into a shell.
- Use automated update tooling, but review updates as code changes.

## 4. Secure credentials

- Prefer workload identity federation / OIDC and short-lived credentials over stored cloud keys.
- Scope deployment identities to one environment and the minimum required resources.
- Keep production secrets unavailable to untrusted pull-request workflows.
- Masking log output is not a substitute for preventing secret exposure.
- Never print environment variables, credential files, access tokens, or full process environments.
- Rotate credentials after suspected exposure and audit their use.

## 5. Harden runners

- Prefer ephemeral, isolated runners for sensitive workloads.
- Do not run mutually untrusted jobs on a persistent self-hosted runner.
- Separate production deployment runners from general test runners.
- Keep runner images patched and remove unused software and credentials.
- Restrict network egress where practical; allow only required destinations.
- Do not store long-lived credentials in runner images, caches, or workspaces.
- Clean temporary files and workspaces after jobs.

## 6. Protect artifacts and caches

- Use unique, immutable artifact names and retain provenance metadata.
- Do not trust artifacts produced by untrusted workflows or forks.
- Scope cache keys and avoid sharing privileged caches with untrusted jobs.
- Do not put secrets or sensitive build outputs into caches.
- Verify artifact digests before promotion or deployment.
- Promote the tested artifact; do not rebuild from a mutable branch during deployment.

## 7. Separate deployment environments

- Require explicit approvals for production where appropriate.
- Bind deployment credentials to the intended environment.
- Restrict who can approve and who can deploy.
- Use protected environments, branch/tag restrictions, and deployment concurrency controls.
- Keep staging and production identities separate.
- Record who deployed what, from which revision, and when.

## 8. Required pipeline checks

A practical baseline includes:
- Formatting, linting, and unit/integration tests.
- Secret scanning.
- Dependency vulnerability review.
- Static analysis for relevant languages.
- Infrastructure and container configuration checks where applicable.
- Artifact integrity and provenance checks for release pipelines.

Define severity thresholds and exception handling before enforcing gates. A failed
security check should not be silently ignored; record the finding, owner, decision,
expiry, and compensating controls.

## 9. Incident response

If a pipeline or runner is suspected compromised:
1. Pause affected deployments and isolate compromised runners.
2. Revoke or rotate credentials accessible to the affected workflow.
3. Preserve relevant logs, workflow runs, artifacts, and audit records.
4. Identify affected commits, artifacts, environments, and downstream consumers.
5. Rebuild from a known-good revision using clean runners and credentials.
6. Validate deployed state and communicate according to incident procedures.
7. Record root cause and add preventive controls.

## References

- [GitHub Actions security hardening](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)
- [GitHub Actions workflow permissions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/automatic-token-authentication)
- [OpenSSF Scorecard](https://scorecard.dev/)
