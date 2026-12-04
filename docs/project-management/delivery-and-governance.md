# Delivery and Governance

## Purpose

Delivery governance keeps execution aligned with approved objectives while ensuring decisions, changes, quality, and operational readiness are visible. Governance should enable timely action rather than create meetings and reports without decisions.

## 1. Establish roles and decision rights

Define who is accountable for outcomes, who coordinates delivery, who performs work, who provides specialist advice, and who accepts the result. A lightweight RACI can clarify responsibilities:

- **Responsible:** performs the work.
- **Accountable:** owns the outcome and final decision; normally one role per activity.
- **Consulted:** provides input before a decision or action.
- **Informed:** receives relevant updates.

RACI is a communication aid, not a substitute for delegated authority or legal accountability.

## 2. Set a useful operating cadence

Choose check-ins based on delivery speed and risk. A simple cadence might include:

- Short execution check-ins to surface blockers and near-term work.
- A periodic delivery review covering milestones, scope, capacity, risks, and decisions.
- Stakeholder updates at agreed intervals or decision points.
- Retrospectives at meaningful increments or closure.

Each meeting should have a purpose, owner, expected preparation, and recorded actions. Use asynchronous updates when a meeting adds no value.

## 3. Report status honestly

A useful status report summarizes:

- Overall status and reporting period.
- Progress against outcomes and milestones.
- Work completed and evidence.
- Next priorities and upcoming decisions.
- Scope, schedule, cost, or quality variance.
- Material risks, issues, dependencies, and mitigations.
- Decisions or support required, with an owner and due date.

Use a consistent status definition. For example, green means the agreed plan remains achievable; amber means intervention or a decision is needed to protect it; red means a baseline objective or commitment is already unlikely or missed. Explain the reason rather than relying on a color alone.

Never report work as complete solely because implementation has finished; use the agreed verification and acceptance evidence.

## 4. Control decisions and changes

Record material decisions with date, context, options considered, rationale, decision-maker, consequences, and review conditions. Track changes against the approved baseline and communicate approved updates to affected stakeholders.

A decision log helps prevent repeated debate and makes later review possible. See the [decision log template](../templates/decision-log.md).

## 5. Apply quality and security gates

Define proportionate gates before delivery begins. Examples include requirements review, peer review, automated tests, security analysis, privacy review, release approval, backup and recovery checks, monitoring, support readiness, and rollback planning.

For cybersecurity engineering or security research activities, verify authorization and scope before testing. Protect credentials, sensitive evidence, and personal data. Findings should have reproducible evidence, severity rationale, remediation ownership, and a retest or closure method.

## 6. Accept and hand over deliverables

Acceptance should be performed by the agreed authority against documented criteria. Record accepted items, rejected items, exceptions, outstanding defects, and any residual risk accepted.

Handover may include:
- Operational owner and support route.
- Architecture and configuration records.
- User and administrator guidance.
- Monitoring, alerting, and recovery procedures.
- Access ownership and credential transfer through approved channels.
- Known limitations, open issues, and maintenance responsibilities.

Do not place passwords, tokens, private keys, or other secrets in project reports or repositories.

## 7. Close and learn

A project can close when agreed deliverables are accepted or formally dispositioned, outstanding work has an owner, operational responsibilities are transferred, approvals are recorded, and financial or supplier matters are resolved where relevant.

A closure review should capture:
- Objectives achieved and evidence.
- Variance from the approved plan and why it occurred.
- What worked and what did not.
- Risks or issues carried into operations.
- Follow-up actions, owners, and due dates.
- Records to retain and any information to securely dispose of.

## Delivery checklist

- [ ] Roles, authority, and escalation routes are clear.
- [ ] Cadence and reporting expectations are agreed.
- [ ] Status is evidence-based and variances are visible.
- [ ] Decisions and material changes are recorded.
- [ ] Quality and security gates are completed.
- [ ] Deliverables are accepted against agreed criteria.
- [ ] Operational handover and support ownership are confirmed.
- [ ] Residual risks and open actions have owners.
- [ ] Closure and lessons learned are documented.
