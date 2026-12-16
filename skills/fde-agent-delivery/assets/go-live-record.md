# Go-live decision record: [use case name]

**Decision: GO / NO-GO** on [date]
Decision owner: [one name]
Release candidate: agent version [n], dataset version [n]
Acceptance criteria locked on: [date], before the results below

## Evidence against the bar

| ID | Criterion | Target | Held-out result | Shadow result | Evidence | Status |
|---|---|---|---|---|---|---|
| A1 | | | | | [run ID, report, grading sheet] | met / not met / no evidence |

"No evidence" counts as not met.

Critical errors observed: [count, each with its disposition]

## Operational readiness

| Item | Status | Evidence |
|---|---|---|
| Single decision owner named | | |
| Agent owner named | | |
| Rollback trigger defined | | |
| Cutover plan covers in-flight cases | | |
| Human review plan and taper conditions | | |
| Users trained: scope, escalate, override | | |
| Runbook | | |
| A failure can be traced to a transcript and an agent version | | |
| Load test passed against each system's limits | | |
| Promotion changed credentials and routes only, not the agent | | |
| Governance and control documents updated | | |

## Rollout plan

Shape: all at once / specific case types first / time-boxed pilot

| Phase | Case types | Human review level | Evidence needed to move on | Planned date |
|---|---|---|---|---|
| 1 | [best performers in shadow mode] | | | |

**Rollback trigger**

- Metric:
- Threshold:
- Window:
- Action and who takes it:
- Where cases go meanwhile:

**Change management, per user group**

| Group | Why use it | What gets easier | What changes | What stays with them |
|---|---|---|---|---|
| | | | | |

## Maintenance

| Responsibility | Owner | Cadence |
|---|---|---|
| Sampled QA on live output | | |
| Regression evals on every change, model upgrades included | | |
| Drift and cost-per-case alerts | | |
| Reviewer-found errors added to the golden dataset | | |
| Agent instructions and SOP kept in sync | | |
| Runbooks, eval suite, prompts, rollback procedure kept current | | |

Release process: prompt, tool, and model changes go through [the company's release process].

## If NO-GO

| Gap | Path: keep hillclimbing / narrow scope / approvers change the criterion | Owner | Revisit |
|---|---|---|---|
| | | | |

## Sign-off

| Role | Name | Date | Signature |
|---|---|---|---|
| Decision owner | | | |
| Business sponsor | | | |
| [governance stakeholder] | | | |
