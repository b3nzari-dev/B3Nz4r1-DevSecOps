# Risk and Issue Management

## Purpose and distinction

A **risk** is an uncertain event or condition that, if it occurs, may affect objectives. An **issue** is a current event, problem, or condition that already requires action. A risk can become an issue when it occurs; retain the history so the team can learn from it.

A dependency is something the project relies on. A dependency may create a risk, become an issue, or simply need active tracking.

## 1. Identify risks early and continuously

Use planning reviews, technical reviews, stakeholder discussions, assumption checks, retrospectives, and supplier or operational assessments. Consider threats and opportunities across:

- Scope and requirements.
- Schedule, cost, and capacity.
- Technology, integration, and architecture.
- Security, privacy, legal, and compliance.
- Suppliers, access, and external dependencies.
- Quality, resilience, operations, and adoption.

Write each risk as a cause, uncertain event, and potential effect. This makes it easier to select a meaningful response.

## 2. Assess consistently

A simple qualitative model can use likelihood and impact scores from 1 to 5. Multiply them for a rough priority indicator, but do not treat the result as a precise probability or replace judgment with arithmetic.

| Score | Likelihood | Impact |
|---|---|---|
| 1 | Rare | Negligible |
| 2 | Unlikely | Minor |
| 3 | Possible | Moderate |
| 4 | Likely | Major |
| 5 | Almost certain | Critical |

Define local escalation thresholds before using scores. Consider impact on safety, legal duties, security, service continuity, and reputation separately; a low numerical score must not suppress a mandatory escalation.

## 3. Choose and track a response

Common threat responses:

- **Avoid:** change the plan to remove the exposure.
- **Mitigate:** reduce likelihood or impact.
- **Transfer/share:** allocate part of the exposure contractually or with another party; accountability may still remain.
- **Accept:** consciously retain the exposure within approved authority and monitor it.

For opportunities, consider exploiting, enhancing, sharing, or accepting them. Every response needs an owner, actions, due dates, and a trigger or review point.

## 4. Manage issues

For each issue, record the observed condition, date identified, impact, urgency, owner, containment, corrective action, target resolution date, escalation, and status.

Prioritize containment when an issue could cause ongoing harm. For security incidents, follow the organization's incident-response process and preserve evidence; a project issue log is not a substitute for incident handling.

## 5. Escalate and review

Escalate when agreed thresholds are exceeded, a decision is outside the owner's authority, a milestone or service is threatened, or legal/security obligations may be affected. State the decision needed, deadline, options, and consequences of delay.

Review open risks and issues at a cadence proportionate to their volatility. Close an item only when its response is complete, the exposure is accepted by the right authority, or the issue is resolved and verified. Record residual risk.

## Example risk statement

**Cause:** a required external test environment is controlled by another team. **Event:** access may not be granted by the planned start date. **Effect:** integration testing and the release milestone may be delayed.

Possible response: request access early, agree an owner and escalation date, prepare a representative local test environment if acceptable, and track the external approval as a dependency.

## Risk and issue record fields

| Field | Purpose |
|---|---|
| ID and type | Unique identifier; risk, issue, or dependency |
| Description | Cause-event-effect for risks; observed facts for issues |
| Category | Scope, schedule, technical, security, supplier, etc. |
| Likelihood / impact | Assessment, where applicable |
| Priority | Agreed rating and escalation threshold |
| Owner | One person accountable for follow-up |
| Response / action | Specific next steps and contingency |
| Trigger / due date | When to act or review |
| Status | Open, in progress, monitoring, escalated, closed |
| Decision / residual exposure | Approval and remaining impact |

Use the [risk register template](../templates/risk-register.md) to start a register.
