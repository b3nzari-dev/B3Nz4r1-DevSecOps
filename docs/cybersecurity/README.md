# Cybersecurity Engineering

This section documents practical, defensive security engineering methods. It is
intended to help teams turn security requirements into repeatable design,
implementation, verification, and operational practices.

## Core practice areas

| Area | Engineering outcome |
| --- | --- |
| Security architecture | Trust boundaries, assets, threats, and security controls are documented. |
| Secure configuration | Systems use reviewed, minimal, supportable configurations. |
| Identity and access | Access is authenticated, authorized, least-privileged, and auditable. |
| Application security | Common weaknesses are prevented and tested throughout delivery. |
| Vulnerability management | Findings are validated, prioritized, assigned, remediated, and retested. |
| Detection and response | Relevant events are logged, monitored, investigated, and used to improve controls. |
| Resilience | Backups, recovery procedures, and dependencies are tested. |

## Engineering workflow

1. **Understand the system.** Identify its purpose, owners, users, data, dependencies,
   deployment environments, and operational constraints.
2. **Define security requirements.** Translate business, legal, contractual, and
   threat-driven needs into testable requirements.
3. **Model threats.** Map entry points, trust boundaries, sensitive assets, and
   plausible abuse cases. Record assumptions and unresolved questions.
4. **Select controls.** Prefer layered controls that are proportionate to risk and
   can be maintained by the operating team.
5. **Implement securely.** Apply secure defaults, least privilege, input validation,
   safe error handling, and controlled changes.
6. **Verify.** Use code review, automated checks, configuration review, and
   authorized testing. Preserve enough evidence to reproduce the result.
7. **Operate and improve.** Monitor control effectiveness, manage vulnerabilities,
   test recovery, and revisit assumptions after material changes.

## Minimum review checklist

- [ ] System owner, purpose, scope, and data classification are known.
- [ ] Trust boundaries and externally reachable interfaces are documented.
- [ ] Authentication and authorization decisions are explicit and tested.
- [ ] Secrets are not committed to source control or exposed in logs.
- [ ] Components and dependencies have an ownership and update process.
- [ ] Secure configuration and deployment settings are reviewed.
- [ ] Logs capture security-relevant events without unnecessarily collecting secrets
      or sensitive personal data.
- [ ] Backups and recovery procedures are protected and periodically tested.
- [ ] Security findings have owners, priorities, due dates, and retest evidence.
- [ ] Exceptions are documented, approved, time-bounded, and reviewed.

## Related guidance

- [Security engineering baseline](security-engineering-baseline.md)
- [Vulnerability management workflow](vulnerability-management.md)
- [Security assessment report template](../templates/security-assessment-report.md)

## Reference frameworks and standards

Use the edition applicable to the system and record the version consulted.

- [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework)
- [NIST SP 800-53: Security and Privacy Controls](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
- [OWASP Application Security Verification Standard](https://owasp.org/www-project-application-security-verification-standard/)
- [CIS Critical Security Controls](https://www.cisecurity.org/controls)

## Responsible practice

Testing must be explicitly authorized and remain within documented scope. Do not
test third-party systems, accounts, or data without permission. Avoid destructive
actions and unnecessary access to personal or confidential information. Handle
evidence securely, redact sensitive values, and follow applicable disclosure
requirements.

This documentation is educational engineering guidance, not a substitute for
system-specific risk assessment, legal advice, or a formal compliance evaluation.
