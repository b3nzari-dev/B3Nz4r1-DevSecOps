# Dependency and Software Supply-Chain Security

## Objectives

Know what goes into a build, reduce unnecessary dependencies, detect vulnerable
components, and preserve evidence connecting a released artifact to its source
and build process.

## 1. Inventory and control dependencies

- Declare direct dependencies in the project's standard manifest.
- Commit lockfiles for applications and tools that support deterministic resolution.
- Review lockfile changes as part of code review.
- Prefer maintained packages from trusted registries and publishers.
- Avoid unnecessary, abandoned, duplicate, or overly broad dependencies.
- Pin versions according to the ecosystem's normal dependency-management model.
- Use registry allowlists or namespace controls where the platform supports them.
- Treat package install scripts and build plugins as executable code.

A lockfile improves repeatability; it does not prove that a package is safe.

## 2. Assess vulnerability findings

For each finding, record:
- Package name, version, ecosystem, and dependency path.
- Advisory identifier and affected version range.
- Whether the vulnerable code is present and reachable in the deployed feature.
- Exposure, privileges, data sensitivity, and realistic impact.
- Available fixed version or mitigation.
- Owner, due date, decision, and retest evidence.

Prioritize using exploitability and system context, not severity score alone.
Internet exposure, reachable vulnerable functionality, privileged execution, and
sensitive data access can materially increase risk.

If no fix exists, document compensating controls, monitor for updates, and set a
review date. Do not suppress an alert indefinitely without an accountable decision.

## 3. Generate and use an SBOM

A Software Bill of Materials (SBOM) is a machine-readable inventory of components
in a software artifact. Generate it from the actual build or release artifact where
possible, not only from a source manifest.

Include, as supported:
- Component name, version, package URL (PURL), and supplier.
- Direct and transitive dependency relationships.
- Known identifiers and licensing information.
- SBOM format and generation tool/version.
- The artifact digest or release identifier to which it applies.

Common formats include SPDX and CycloneDX. Validate the SBOM, protect it from
tampering, and retain it with the release record. An SBOM is an inventory, not a
security certification or proof that components are vulnerability-free.

## 4. Build integrity and provenance

- Build from a reviewed, immutable source revision.
- Use controlled and documented build environments.
- Minimize network access and mutable inputs during builds.
- Record toolchain versions and relevant build parameters.
- Generate artifact digests and verify them before deployment.
- Where feasible, generate signed provenance describing source, builder, and build process.
- Protect signing identities and verification policy separately from build execution.
- Promote the same artifact through test and production environments.

Provenance is useful only when consumers verify it against a trusted policy and
protect the identity that issued it.

## 5. Third-party and vendor components

Before adopting a material dependency or hosted build service, assess:
- Maintenance and security response history.
- Publisher identity and package namespace ownership.
- Release integrity and availability of source.
- Data access and permissions required.
- License obligations and transitive licensing.
- End-of-life policy and migration options.

Reassess high-impact dependencies periodically and when ownership or maintenance changes.

## 6. Response workflow

1. Receive an advisory from a trusted source or scanner.
2. Match affected package coordinates and versions to the dependency inventory.
3. Determine whether the component is included in a shipped artifact.
4. Assess reachability, exposure, and impact.
5. Upgrade to a fixed release or apply a documented mitigation.
6. Rebuild, rerun tests and scans, and verify the resulting artifact.
7. Update the SBOM and release evidence.
8. Close the finding only after evidence supports remediation.

## References

- [CISA SBOM resources](https://www.cisa.gov/sbom)
- [SPDX specifications](https://spdx.dev/)
- [CycloneDX](https://cyclonedx.org/)
- [SLSA](https://slsa.dev/spec/)
- [OpenSSF Scorecard](https://scorecard.dev/)
