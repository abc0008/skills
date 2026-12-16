# Phase 2: Discover and design (Steps 02-05)

Goal: a written, reviewed description of the work, the agent, the platform, and the bar, before anything is built.

Contents: Step 02 Discover, Step 03 Agent architecture, Step 04 Agent platform, Step 05 Acceptance criteria, pressure-testing the package.

## Step 02: Discover

Discovery is a series of deep-dive sessions with the business SMEs and the engineers, watching the workflow end to end and writing down each step and every system and tool it touches.

**Start the ARD on day one.** An Agent Requirement Document that exists from the first session, even mostly empty, turns later sessions into "fill these specific gaps" instead of open conversation. Use `assets/ard-template.md`.

**What to ask for up front**

- The current SOPs and any documented edge cases
- One business DRI
- SMEs with review time already on their calendars
- Recordings or transcripts of the sessions, so they can be analyzed afterwards for steps and edge cases people did not think to mention

**How to run a session**

1. Have the SME do a real case while narrating, not describe the process from memory. The description is the SOP; the demonstration is the work.
2. For each step capture: the trigger, the inputs and where they come from, the system used, the decision made, the rule or judgment behind it, the output, and where it goes next.
3. Ask for the cases that break the pattern: "When does this take three times as long? What do the new people get wrong?"
4. After the session, update the ARD and list what is still open, each item with an owner.

**Baseline metrics.** Record volume, cycle time, error rate, and whatever quality measure the team already uses. These become the baseline that value is measured against, and Step 05's business metrics need them. If no baseline exists, say so in the ARD and propose how to measure one before the build. A value claim with no baseline cannot be proven later.

**ARD contents**

- Business problem and impact
- Current-state workflow
- Proposed agent scope
- Guardrails and human review
- Evaluation and success criteria
- Security and governance
- Roles, risks, and timeline

Every risk gets an owner during discovery, not afterwards.

## Step 03: Design the agent architecture

**Redesign the process first.** Do not bolt an agent onto the current steps. Ask which steps disappear, which are new, and which change once an agent is in the flow. Then decide how the new process connects to the workflows around it.

Write the target state at the same level of detail as the current state. SMEs can then put the two side by side and confirm nothing was dropped. A vague target state is where missing steps hide.

For each step of the target state, decide:

- Who does it: the agent, a person, code, or another system
- Where a person reviews the agent's work
- What happens to a case the agent cannot handle

Then specify the agent itself:

| Element | Decide |
|---|---|
| Triggers | Schedule, upstream event, or user request |
| Tools | What the agent needs to read and write, per task |
| Decision points | Where the agent applies policy, and which policy |
| Escalation paths | When it stops and who gets the case |
| Sub-agents | How work splits across sub-agents and tools, and why a split is needed at all |

Start with the simplest design that could work. Add sub-agents only when one context or one tool set cannot hold the job.

## Step 04: Design the agent platform

| Part | What it covers |
|---|---|
| MCP servers | The connection from the agent to company systems. Usually one per source system, owned by that system's team. Design tools around the tasks the agent performs, not as a mirror of every API endpoint |
| MCP gateway | One authenticated endpoint in front of every server. It checks identity, authorizes each tool, logs every call, and routes by credential to a frozen copy for evals or to live systems for production |
| Agent runtime | A sandboxed, containerized environment that is identical for evals and production: pinned harness, resource limits, credentials fetched from the secrets vault at startup, outbound traffic through the egress proxy |
| Observability | Every transcript stored with agent version and case ID, searchable, hosted inside the network, with access and retention set by compliance |
| Evaluation harness and release pipeline | A runner that loads cases, runs trials and graders, and writes results to observability; tagged versions are promoted only when the regression suite meets its thresholds |
| Supporting infrastructure | Container lifecycle and session state storage |

The design test for the whole platform: moving the agent from eval to production changes a credential and a route, and nothing in the agent. `references/infrastructure.md` has the full component list with owners, the design rules, and what to request in week one.

**Prefer one shared platform** per enterprise or business unit: a shared runtime and an MCP gateway. The first agent pays for it. Every later agent builds on it instead of redesigning it, which is what makes the loop fast on the second pass.

Shared does not mean built in advance. Let the first few real use cases decide and prove the platform work, and build the shared pieces through them. A platform designed ahead of any use case tends to delay the value it was meant to speed up.

**Hosting** is Anthropic-hosted, a third-party provider, or self-hosted. Teams usually decide on three things: where the data has to live, what platform operations already exist, and who will maintain the agent. Present those three as the decision frame, and check current product documentation before naming specific hosted offerings, since they change.

If a platform already exists, this step shrinks to "what does this agent need that the platform lacks?"

## Step 05: Design acceptance criteria

Agree these in writing with the people who will approve go-live, before the build starts. Use `assets/acceptance-criteria.md`.

| Category | What it pins down |
|---|---|
| Accuracy targets | How accuracy is measured, including sampling coverage and regression testing. Targets can be tiered by risk |
| Critical errors | A short list, agreed with risk and compliance, of mistakes the agent must never make or must always catch |
| Human-in-the-loop checkpoints | Guardrails on high-risk or irreversible actions |
| Entitlements | Which systems and data the agent can read or write, and which tasks stay human-only |
| Interaction | How the agent is triggered, where users see its output, how they escalate or override it |
| Business metrics | Leading and lagging measures, each with a baseline |

**The lifecycle of a target.** Treat the first numbers as a starting point. Adjust them once after real experiments show what is achievable. Then lock them before production testing. From that point the bar does not move. If someone wants to move it later, that is a new decision by the approvers, recorded as such, and not a quiet edit.

**The numbers come from the approvers.** The source gives none. Ask what error rate the current human process runs at, since that is the most defensible anchor, and ask risk and compliance for the critical-error list directly.

**Make every criterion gradable.** For each one, write how it will be measured and by which kind of grader (a code check, a rubric scored by a model, or SME review). A criterion nobody can measure will be argued about at go-live.

**Settle meaning with examples.** Two people can read the same criterion and picture different behavior on an edge case. For each criterion, write two or three concrete cases with the approver, at least one that passes and one that fails, and include an edge case. Writing the test is where the disagreement shows up, and it is far cheaper to find it here than at sign-off.

## Pressure-testing the package

Before the criteria lock, review the ARD and criteria from the point of view of each person who has to live with them: risk and compliance, a senior practitioner, platform and security, the eval lead, and the operations owner. Typical gaps: a step dropped between current and target state, a criterion with no baseline, an entitlement broader than the task needs, no route for cases the agent cannot handle.

Where workflows are available, `workflows/ard-redteam.js` runs those five reviews in parallel, verifies each finding against the documents, and returns one ranked gap list (see `references/dynamic-workflows.md`). Otherwise do the five passes yourself, one lens at a time.

The output is a list of gaps and questions for the DRI. It does not replace the DRI's review.
