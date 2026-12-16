# Agent Requirement Document: [use case name]

Version [n] · [date] · Business DRI: [name] · Status: draft / reviewed by DRI

Start this on day one of discovery and fill it as sessions happen. Leave open items visible.

## 1. Business problem and impact

- The problem, in the business's words:
- Who feels it and how often:
- Expected impact and the metric that will show it:

**Baseline (measured, with source and period)**

| Metric | Baseline | Source | Period |
|---|---|---|---|
| Volume | | | |
| Cycle time | | | |
| Error rate | | | |
| [the team's own quality measure] | | | |

## 2. Current-state workflow

| # | Step | Who | System or tool | Inputs | Decision or rule applied | Output | Goes to |
|---|---|---|---|---|---|---|---|
| 1 | | | | | | | |

Edge cases experienced staff handle that the SOP does not describe:

- [case, how it is handled today]

## 3. Proposed agent scope

**Target-state workflow** (same level of detail as section 2, so the two can be compared line by line)

| # | Step | Who: agent / person / code / system | What changed from today | Human review? |
|---|---|---|---|---|
| 1 | | | new / removed / changed / same | |

- In scope:
- Out of scope:
- Connections to neighbouring workflows:

**Agent design**

| Element | Design |
|---|---|
| Trigger | schedule / upstream event / user request |
| Tools | [tool: what it reads or writes] |
| Decision points | [decision: the policy it applies] |
| Escalation paths | [condition: who receives the case] |
| Sub-agents | [split and reason, or "single agent"] |
| Cases the agent cannot handle | [what happens to them] |

## 4. Guardrails and human review

- High-risk or irreversible actions, and the checkpoint on each:
- Tasks that stay human-only:
- How a user overrides the agent:

## 5. Evaluation and success criteria

Summary here; full detail in `acceptance-criteria.md` and `eval-plan.md`.

- Accuracy targets and how they are measured:
- Critical errors (never make / always catch):
- Golden dataset source:
- Business metrics, leading and lagging:

## 6. Security and governance

- Systems and data the agent can read:
- Systems and data the agent can write:
- Sensitive data handling:
- Review path, its owner, and the date it started:
- Governance or control documents that will need updating:

**Platform**

| Part | Design |
|---|---|
| MCP servers | [one per source system, with its owner; tools shaped around tasks] |
| MCP gateway | [one endpoint; identity and per-tool authorization; eval and production separated by credential and route] |
| Backend capacity | [rate limits per system; estimated peak agent load; load-test replica] |
| Runtime | [sandboxed container, same for eval and production; secrets from the vault; egress allow-list] |
| Observability | [transcript store; who can view; retention; hosted where] |
| Eval harness and release pipeline | [who builds the runner; what gates a release] |
| Supporting infrastructure | [container lifecycle, session state] |
| Hosting | [choice and reason: data location, existing platform operations, who maintains it] |
| Shared platform | [what is reused, what this agent adds] |

## 7. Roles, risks, and timeline

| Role | Name |
|---|---|
| Executive sponsor | |
| Business DRI | |
| SME lead and reviewers (hours per week) | |
| Tech lead | |
| Connector engineer | |
| Risk and compliance contact | |
| Go-live decision owner | |
| Agent owner after go-live | |

| Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|
| | | | [every risk has a name here] | |

| Milestone | Target date | Depends on |
|---|---|---|
| Access and environment ready | | |
| Security review complete | | |
| Acceptance criteria locked | | |
| Bar cleared on golden set | | |
| Shadow mode start and exit | | |
| Go/no-go | | |

## Open questions

| # | Question | Owner | Needed by |
|---|---|---|---|
| 1 | | | |
