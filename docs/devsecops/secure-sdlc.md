# Secure Software Development Lifecycle

## Purpose

Make security a continuous engineering activity rather than a final-stage audit.
The lifecycle below applies to applications, services, infrastructure code, and
automation. Scale the depth of each activity to the system's exposure and impact.

## 1. Plan

- Identify business purpose, data types, users, system owners, and dependencies.
- Classify information and identify legal, privacy, retention, and availability needs.
- Define security requirements alongside functional and operational requirements.
- Identify abuse cases and measurable acceptance criteria.
- Record assumptions, out-of-scope components, and decision owners.

**Evidence:** approved requirements, data classification, risk register, and change record.

## 2. Design

- Draw a system context and data-flow diagram, including external services and trust boundaries.
- Identify entry points, privileged operations, sensitive data stores, and administrative paths.
- Perform threat modeling for material changes. Consider spoofing, tampering,
  repudiation, information disclosure, denial of service, and elevation of privilege.
- Choose secure defaults: deny by default, least privilege, explicit authorization,
  protected transport, and minimal data collection.
- Review authentication, session handling, authorization, input validation,
  error handling, logging, backup, and recovery designs.

**Evidence:** reviewed architecture, threat model, security requirements, and mitigations.

## 3. Implement

- Use supported language runtimes and maintained frameworks.
- Require peer review and protect critical branches.
- Validate input at trust boundaries; use parameterized database operations.
- Enforce authorization on the server for every protected action and object.
- Encode output for its destination context; avoid unsafe dynamic evaluation.
- Handle errors without exposing secrets, tokens, stack traces, or sensitive records.
- Keep credentials out of source code and use approved secret stores.
- Keep dependencies declared and locked; avoid unnecessary packages.
- Apply secure coding standards relevant to the language and framework.

**Evidence:** reviewed changes, lockfiles, static-analysis results, and secret-scan results.

## 4. Verify

Select checks based on the threat model and application type:

| Check | Typical purpose |
|---|---|
| Unit and integration tests | Verify expected behavior and security-relevant invariants |
| Static analysis (SAST) | Identify risky code patterns before execution |
| Dependency analysis (SCA) | Identify vulnerable or disallowed components |
| Secret scanning | Detect credentials accidentally committed to source |
| Infrastructure/configuration scanning | Detect insecure deployment definitions |
| Dynamic testing (DAST) | Test running application behavior in an authorized test environment |
| Container/image scanning | Identify vulnerable packages and image misconfiguration |
| Manual security review | Assess authorization, business logic, and complex trust boundaries |

Automated findings require triage. Confirm reachability and impact where practical;
do not dismiss findings solely because a scanner labels them noisy. Testing must
remain within owned or explicitly authorized environments.

**Evidence:** test reports, triage decisions, reproducible findings, and remediation records.

## 5. Release

- Build from a reviewed, identified source revision.
- Restrict who can approve and initiate production deployment.
- Use protected environments and short-lived deployment credentials where supported.
- Publish checksums and retain build metadata appropriate to the risk.
- Promote the same immutable artifact between environments; avoid rebuilding
  different bytes for production after testing.
- Document release owner, deployment window, rollback criteria, and recovery procedure.

**Evidence:** source revision, build record, artifact digest, approvals, and deployment record.

## 6. Operate and improve

- Monitor authentication, authorization failures, administrative actions, and relevant security events.
- Patch supported runtimes, frameworks, operating systems, and dependencies.
- Review access regularly and remove unused identities and credentials.
- Test backups and restoration, not merely backup job completion.
- Track vulnerabilities through remediation and retest.
- Feed incidents, near misses, and lessons learned into requirements and threat models.

**Evidence:** monitoring records, patch status, access reviews, restore-test results, and incident actions.

## Change-based security review

A change deserves an explicit security review when it introduces or materially alters:
- Authentication, authorization, identity, or trust relationships.
- Sensitive data collection, storage, processing, export, or retention.
- Network exposure, service-to-service communication, or administrative interfaces.
- File upload, parsing, deserialization, command execution, or template rendering.
- Cryptography, key handling, secrets, or security configuration.
- CI/CD permissions, build logic, deployment identities, or artifact publishing.

## Risk acceptance

A risk exception must identify the affected asset, threat, likelihood and impact,
compensating controls, accountable approver, expiry date, and remediation plan.
Acceptance is not a substitute for recording or communicating the residual risk.

## Reference frameworks

- [NIST SSDF SP 800-218](https://csrc.nist.gov/pubs/sp/800/218/final)
- [OWASP SAMM](https://owaspsamm.org/)
- [OWASP Application Security Verification Standard](https://owasp.org/www-project-application-security-verification-standard/)
