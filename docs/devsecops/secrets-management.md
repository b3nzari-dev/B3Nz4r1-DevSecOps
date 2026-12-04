# Secrets Management

## Scope

Secrets include passwords, API tokens, private keys, signing material, database
credentials, session-signing keys, and certificates with private keys. Treat any
credential that grants access or proves identity as sensitive.

## 1. Prevent secret introduction

- Never commit real secrets to source code, configuration examples, issue reports, or documentation.
- Use clearly fake placeholders such as `REPLACE_WITH_SECRET`.
- Keep local secret files out of version control and restrict their filesystem permissions.
- Enable secret scanning for repositories and incoming changes.
- Review generated logs, crash reports, test fixtures, and build artifacts for accidental disclosure.
- Do not rely on obfuscation, Base64 encoding, or client-side environment variables to protect secrets.

If a secret is committed, deleting the line in a later commit does not revoke it.

## 2. Store and deliver secrets safely

Use a managed secret store or platform-native secret mechanism appropriate to the
deployment environment. Apply:
- Least-privilege read access and separate identities for each application or environment.
- Encryption in transit and at rest, with protected key management.
- Auditable access and administrative changes.
- Runtime injection rather than embedding secrets in source or container images.
- Short-lived credentials or workload identity where available.
- Separation between development, test, staging, and production secrets.

Avoid passing secrets on command lines, where they may appear in shell history or
process listings. Avoid writing them to logs or temporary files. If a file is
required, restrict permissions, use a controlled path, and remove it safely after use.

## 3. Access governance

For every secret, define:
- An owner and business purpose.
- Which workload or person may access it.
- Required scope and permissions.
- Creation date, expiry or rotation policy, and last review.
- Revocation procedure and dependent services.

Review access after role changes, service changes, incidents, and periodically.
Remove unused credentials and avoid shared human accounts.

## 4. Rotation and revocation

Rotate credentials:
- On a defined schedule based on risk and provider capability.
- When an employee, vendor, workload, or integration no longer needs access.
- After suspected exposure, unauthorized access, or accidental publication.
- When cryptographic or provider guidance requires replacement.

Use an overlap or staged rotation process when services need time to adopt the new
credential. Verify that old credentials are revoked and that dependent services
continue to operate. Record the rotation without recording the secret value.

## 5. Exposure response

If a secret may have been exposed:
1. Treat it as compromised; do not wait for proof of misuse.
2. Identify its owner, scope, permissions, and dependent systems.
3. Revoke or rotate it using the provider's supported process.
4. Review access logs and activity for unauthorized use.
5. Remove the secret from active files, logs, artifacts, and caches where feasible.
6. Assess repository history and distribution. Rewrite history only when necessary
   and coordinated; history cleanup does not replace revocation.
7. Add preventive controls and document the incident.

Do not paste the exposed value into chat, tickets, or incident reports. Refer to a
secret identifier or a redacted fingerprint instead.

## 6. Application and pipeline safeguards

- Do not expose server-side secrets to browser bundles or mobile clients.
- Use separate identities for build, publish, and deploy operations.
- Limit secret availability to the exact job and environment that needs it.
- Avoid printing command output that may echo credentials.
- Use approved masking features as a secondary safeguard, not the primary control.
- Test that error messages and telemetry redact sensitive values.

## 7. Verification checklist

- [ ] No real secret is present in source, examples, images, or artifacts.
- [ ] Secret scanning is enabled and findings are triaged.
- [ ] Each secret has an owner, purpose, scope, and expiry/rotation policy.
- [ ] Access is least-privilege and environment-specific.
- [ ] Rotation and revocation have been tested.
- [ ] Logs and error paths do not disclose secret material.

## References

- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [NIST Digital Identity Guidelines](https://pages.nist.gov/800-63-3/)
