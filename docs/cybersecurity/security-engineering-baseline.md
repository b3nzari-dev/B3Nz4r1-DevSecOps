# Security Engineering Baseline

This baseline is a starting point for designing and reviewing systems. Tailor it
to the system's threat model, business requirements, risk tolerance, and operating
environment. A checklist item is not proof of security: verify that the control
works in the actual deployment.

## 1. Scope and asset inventory

Before selecting controls, document:

- System purpose, owner, technical contacts, and supported business processes.
- Environments, network boundaries, entry points, administrative interfaces, and
  exposed services.
- Data types handled, where data is stored, how it moves, and retention needs.
- Applications, libraries, containers, operating systems, cloud services, and
  external integrations.
- Critical dependencies, recovery objectives, and operational constraints.

Keep the inventory current through change management. Identify assets that are
unknown, unsupported, unmanaged, or no longer required.

## 2. Threat modeling

Use a lightweight, repeatable method appropriate to system complexity.

1. Draw a data-flow or component diagram.
2. Mark trust boundaries, identities, privileged paths, and external dependencies.
3. Identify valuable assets and security objectives (confidentiality, integrity,
   availability, authenticity, and accountability).
4. Consider threats such as spoofing, tampering, repudiation, information
   disclosure, denial of service, and privilege escalation.
5. Record abuse cases, existing controls, residual risks, and assumptions.
6. Assign an owner and review date to material risks.

Revisit the model when architecture, data sensitivity, exposure, dependencies, or
privileges change. Do not treat a threat-model diagram as a one-time approval.

## 3. Identity and access management

- Require unique identities; avoid shared human accounts.
- Use strong authentication appropriate to risk; protect administrative accounts
  with multi-factor authentication where supported.
- Apply least privilege and deny access by default.
- Separate ordinary and privileged activity.
- Grant access through approved roles or groups with explicit ownership.
- Review access periodically and promptly remove access that is no longer needed.
- Use short-lived, narrowly scoped credentials for automation where possible.
- Protect recovery and break-glass paths; monitor their use.
- Enforce authorization on the server side for every sensitive operation. Do not
  rely on hidden UI controls as an access-control boundary.

## 4. Secure configuration and system hardening

- Start from supported vendor images and documented secure baselines.
- Remove or disable unnecessary services, packages, accounts, ports, and features.
- Change vendor defaults; prevent default or shared credentials.
- Restrict management interfaces to approved administrative paths.
- Configure host and network firewalls to allow only required traffic.
- Use supported protocols and secure transport for sensitive communications.
- Synchronize system clocks using trusted time sources.
- Manage configuration as reviewed, version-controlled code where practical.
- Detect configuration drift and review exceptions.
- Keep systems and firmware within a defined patch-support lifecycle.

Record the baseline, the source/version used, intentional deviations, and how
compliance is checked.

## 5. Application and API security

- Define trust boundaries and validate all untrusted input at the point of use.
- Use parameterized database queries and safe output encoding appropriate to
  the output context.
- Enforce authentication and object-level authorization on the server.
- Apply request size, rate, and resource limits to reduce abuse and exhaustion.
- Use secure session handling, cookie attributes, and session invalidation.
- Protect state-changing browser requests against cross-site request forgery where
  applicable.
- Configure cross-origin access narrowly; do not treat CORS as authorization.
- Avoid exposing stack traces, secrets, internal paths, or sensitive data in errors.
- Set appropriate security headers and content policies for browser applications.
- Validate file uploads by type, size, content, storage location, and access policy;
  do not trust a filename or client-supplied MIME type alone.
- Keep dependencies maintained and review their provenance and advisories.

Select application controls using a recognized verification standard, such as
OWASP ASVS, and map requirements to tests.

## 6. Secrets and cryptographic protection

- Never commit credentials, private keys, tokens, or production configuration.
- Store secrets in an approved secret manager or protected deployment mechanism.
- Scope credentials to the minimum permissions and rotate them after exposure,
  personnel changes, or according to policy.
- Use established, maintained cryptographic libraries and protocols.
- Do not design custom cryptographic algorithms.
- Protect keys separately from the data they protect; restrict and audit key access.
- Define encryption requirements for data in transit, at rest, and in backups.
- Use password-hashing functions designed for passwords; do not store plaintext
  passwords or reversible password encryption.
- Redact secrets from logs, traces, crash reports, and support bundles.

Encryption does not replace authorization, endpoint security, key management, or
appropriate data handling.

## 7. Logging, monitoring, and incident readiness

Log events needed to detect and investigate security-relevant activity, such as
authentication outcomes, privilege changes, administrative actions, policy
changes, and significant access to sensitive resources.

For each event type, define its purpose, fields, access controls, retention, and
alerting use. Protect logs from unauthorized alteration and access. Avoid logging
passwords, access tokens, private keys, or unnecessary sensitive personal data.

Prepare an incident process that defines reporting channels, roles, triage,
containment authority, evidence handling, communications, recovery, and lessons
learned. Exercise the process. Preserve evidence in a manner appropriate to its
sensitivity and any applicable legal requirements.

## 8. Backup and recovery

- Define recovery time and recovery point objectives with system owners.
- Back up critical data and required configuration.
- Restrict backup access and protect backup copies against alteration or deletion.
- Keep recovery credentials and procedures available to authorized responders.
- Test restoration, not merely backup-job completion.
- Record test date, scope, measured recovery time, failures, and corrective actions.

## 9. Change and exception management

Security-relevant changes should identify the reason, affected assets, risk,
reviewer, test evidence, deployment plan, and rollback approach. Emergency changes
should receive retrospective review.

Every exception should record its owner, justification, affected assets, risk
acceptance authority, compensating controls, expiry date, and review date. Avoid
permanent undocumented exceptions.

## 10. Evidence of implementation

For each important control, retain proportionate evidence such as configuration
reviews, test results, access reviews, patch reports, restoration tests, or
approved risk records. Evidence should be reproducible, dated, access-controlled,
and redacted where necessary.

## Review cadence

Set review intervals according to risk and change frequency. Reassess immediately
after material architecture changes, significant incidents, newly disclosed
vulnerabilities affecting the system, or changes in regulatory or contractual
requirements.
