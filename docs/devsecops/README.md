# DevSecOps

This section documents secure software delivery and operations practices. It is
organized around controls that can be adopted incrementally and verified with
evidence.

## Practice guides

| Guide | Focus |
|---|---|
| [Secure SDLC](secure-sdlc.md) | Integrating security into planning, design, implementation, verification, and operations |
| [CI/CD pipeline hardening](pipeline-hardening.md) | Workflow permissions, trust boundaries, credentials, runners, artifacts, and release gates |
| [Dependency and supply-chain security](dependency-supply-chain.md) | Dependency governance, vulnerability response, SBOMs, provenance, and release integrity |
| [Secrets management](secrets-management.md) | Secret lifecycle, storage, access, rotation, and incident response |
| [Container security](container-security.md) | Image construction, scanning, runtime restrictions, and deployment controls |

## Recommended adoption sequence

1. Map the software lifecycle, assets, owners, and trust boundaries.
2. Protect source control and CI identities with least privilege and strong authentication.
3. Establish reproducible dependency installation and automated security checks.
4. Remove long-lived credentials from pipelines where short-lived identity is available.
5. Build minimal, traceable artifacts and promote the same artifact between environments.
6. Apply runtime restrictions, monitoring, patching, and tested recovery procedures.

## Minimum delivery gate

Before a production release, confirm that:

- Changes have an accountable reviewer and traceable issue or change record.
- Required tests and security checks have completed successfully.
- Critical and high-risk findings have been fixed or explicitly risk-accepted by an authorized owner.
- Dependencies and build inputs are known and lockfiles are reviewed.
- Secrets are not embedded in source, images, logs, or artifacts.
- The artifact can be tied to a source revision and build record.
- Deployment permissions and rollback or recovery steps are documented.

A gate must fail closed for missing required evidence. Exceptions should be time-bound,
scoped, approved, and recorded; they must not silently turn a failed check into a pass.

## How to use these guides

Treat the controls as a baseline, not a certification. Adapt them to the system's
risk, regulatory obligations, threat model, and delivery platform. Record the
control owner, implementation evidence, review date, and any accepted gaps.

## References

- [NIST Secure Software Development Framework (SSDF), SP 800-218](https://csrc.nist.gov/pubs/sp/800/218/final)
- [OWASP Software Assurance Maturity Model (SAMM)](https://owaspsamm.org/)
- [SLSA specification](https://slsa.dev/spec/)
