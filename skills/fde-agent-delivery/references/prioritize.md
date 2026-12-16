# Phase 1: Prioritize (Step 01)

Goal: from a pile of ideas, pick the ones that deserve a dedicated team now, and give every other idea an explicit route so the backlog stops being a guilt list.

Contents: the ambition, Checkpoint A (agent-shaped?), Checkpoint B (ready to build?), routing, day-one actions, rating scale, one use case versus a backlog, common mistakes.

## Before triage: the ambition

Ask what the organization wants from AI and how bold it intends to be: cost, capacity, cycle time, risk reduction, revenue; a quick proof of value or a rebuilt operating model. The same use case ranks differently under each. One or two sentences is enough. Record it at the top of the scorecard. If the user does not know, state the assumption triage will run on.

## Checkpoint A: is it agent-shaped?

### A0. Split the process into steps and look for something cheaper

Real processes mix solution types, so judge steps, not the whole process.

| If a step is | Use | Why not an agent |
|---|---|---|
| Already covered by an existing Claude product or feature | That product | Nothing to build |
| Predicting a number or a class from history | An ML model | Prediction is a trained-model job |
| Finding the best allocation or schedule under constraints | An OR solver | That is optimization |
| Fixed rules, same input always gives the same output | Plain code | Cheaper, testable, auditable |
| One pass over one input: classify, extract, summarize | A single model call | No orchestration needed |

What remains is the agent candidate: multi-step work that needs reasoning between the steps. A common and good outcome is "code for steps 1 to 3, an agent for step 4, a person for step 5". Say that, instead of stretching an agent across the whole thing.

### A1. Technical shape: can an agent do this well?

| Check | The question | Good evidence | A "no" means |
|---|---|---|---|
| Orchestration | Does the work cross several steps and systems, with thinking needed between them? | A workflow that touches two or more systems with branching | Probably a single call or code |
| Judgment | Does each case need context, ambiguity, or policy interpreted? | Staff describe "it depends" cases | Rules cover it, so write code |
| Steerability | Is there a written SOP, policy, or template to steer by? If not, could one be written in days? | A current SOP, or an SME who can dictate one | Nothing to instruct the agent with yet |
| Verifiable output | Is the output structured enough to check: a report, a filing, an extraction, a decision memo? | A defined deliverable a reviewer already checks today | Quality cannot be graded, so it cannot be evaluated |
| Definability | Can the trigger, the inputs, and "done" each be said in one sentence? | Three clean sentences | The scope is still a theme, not a use case |

### A2. Commercial shape: is it worth building?

| Check | The question | Good evidence | A "no" means |
|---|---|---|---|
| Business value | Is there a measurable outcome: cost, cycle time, capacity, revenue, risk? | A metric someone already reports | No way to show it worked |
| Volume and frequency | After counting the cost per case, does the volume pay for it? | Cases per month and minutes per case | A rare task that never earns back the build |
| Error tolerance | Can the process absorb the kind of errors an agent makes? If not, what review or control is needed? | A stated cost of a wrong output | The risk is unpriced |
| Compensating controls | Are there layered checks (maker-checker, reconciliations, attestations) so one miss does not reach the final output? | Named downstream controls | A single point of failure |
| Durability | Will this still matter in a year, or will a model or product release make it moot? | A stable process and regulation | Building something about to be free |

Error tolerance and compensating controls work as a pair. Low tolerance is acceptable when controls are strong; low tolerance with no controls is a stop until review is designed in.

## Checkpoint B: is it ready to build?

Mark each item **in place**, **dated** (a firm date and an owner), or **missing**. The aim is to confirm this before a dedicated team is assigned.

| Item | What "in place" looks like |
|---|---|
| Systems and environments | Source systems and APIs identified, credentials and network paths confirmed, a production-like test environment available, and each system's rate limits known for concurrent agent calls, not for one person clicking |
| Process knowledge | Current SOPs, the decision logic written down, and the tacit edge cases experienced staff handle |
| Data access | Read access to live production data, ideally with snapshots, so evals come from real system data |
| People | A business DRI who can settle disputes, SMEs with protected weekly review time, an engineer for connectors, an executive sponsor, and teams prepared to change how they work |
| Security and compliance | The review path identified and started early enough to run alongside the build |

## Routing

| Route | When | Must come with |
|---|---|---|
| **Build** | Checkpoint A passes and every Checkpoint B item is in place or dated | Day-one actions and a named DRI |
| **Delay** | Agent-shaped, not ready | The short list of what has to change, each with an owner and a date to revisit |
| **Redirect** | A0 found a better solution type for the core of the work | The solution type and who would own it |
| **Backlog** | Agent-shaped in principle, but the commercial case is weak or outranked | A revisit trigger: volume changes, the platform lands, a capability arrives |

Delay is defined in the source. Redirect and Backlog are named there without definitions, so the two rows above are this skill's working definitions. Tell the user that if they ask where the definitions come from.

## Day-one actions

Whatever the route, a Build or Delay verdict should start the slow items immediately. For an agent acting on live systems that means the week-one request list in `references/infrastructure.md`: production data access, backend access and capacity, the test-case schema with a first few SME-written cases, the gateway, the runtime, transcript storage, a named engineer for the eval harness, and written security requirements, plus SME calendar holds. List them with owners at the bottom of the scorecard. These are what set the go-live date.

A lighter solution type needs a lighter list. The same reference says what is enough for a single model call, a document-reading task, or an early low-risk win.

## Rating scale (default)

Rate each A1 and A2 check **yes**, **partial**, **no**, or **unknown**. Do not add the ratings into a score. A sum hides the fact that one "no" on definability, or on error tolerance without controls, matters more than four "yes" answers elsewhere.

- A "no" on any A1 check means Redirect or Delay until it is fixed.
- "Unknown" is a question for the user with an owner. It is never a pass and never a zero. Three or more unknowns means the route is "not triaged yet: here are the questions".
- When ranking several Build candidates, compare them in pairs (which would you staff first, and why) instead of scoring each in isolation. Pairwise comparison is steadier across a long list.

## One use case versus a backlog

**One use case:** work through A0, A1, A2, B in conversation. Ask only for what the description does not already say, and ask it in one batch. Fill `assets/triage-scorecard.md`.

**A backlog (tens to hundreds):** this is a fan-out. Use `workflows/triage-backlog.js` where workflows are available (see `references/dynamic-workflows.md`). It scores every item against this file, challenges each Build verdict, and writes a ranked report. Without workflows, triage in batches and say how many were covered.

## Common mistakes

- Calling a deterministic process "agentic" because it has many steps. Step count is not judgment.
- Treating "we have the data" as data access. Access means the team can read live production data in a form evals can be built from.
- Passing "people" because a sponsor exists. The constraint is nearly always SME review hours per week.
- Leaving security review for later. It is the item most likely to be the long pole.
- Assuming a system that copes with its human users will cope with an agent. Limits set for clicking can fail under concurrent calls.
- Giving every idea a Build to be agreeable. A triage that routes nothing away has not triaged anything.
