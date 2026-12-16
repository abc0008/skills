# Phase 3: Build, evaluate, and prove it in production (Steps 06-10)

Goal: an agent that clears the locked bar on real cases, running in the production environment beside the current process.

Contents: Step 06 Prototype, Step 07 Evals, Step 08 Hillclimb, Step 09 Production environment, Step 10 Shadow mode.

## Step 06: Build the prototype

The SOP and the ARD are the first spec. A prototype has four parts:

| Part | Holds |
|---|---|
| System prompt | The agent's role, scope, and rules of engagement |
| Skills | How the work is done, step by step, as the SOP describes it |
| Tools | The reach into company systems |
| Knowledge | Policies, reference data, and templates the agent draws on |

Sequence: get SMEs reacting to a demo first, because their reactions surface requirements no document captured. Then build the first working version on the runtime chosen in Step 04.

Write the SOP into skills more or less as the SMEs do the work, in their vocabulary. When an SME settles an ambiguity during the build, note it. It flows back into the SOP in Step 13.

Turn on tracing with the first prototype, before any eval exists. Every run should leave a record of inputs, tool calls, reasoning, and output. Reading a few dozen of those traces and noting what went wrong is the cheapest eval there is, and Steps 07 and 08 both depend on having them.

## Step 07: Create evals

Use `assets/eval-plan.md`.

### The golden dataset

Real cases, each with the inputs exactly as the agent sees them and the output the work should produce.

**Source, best to worst**

1. A snapshot of every production system the agent reads, covering all cases in a period, served through mock MCP servers that behave like production. This is the target.
2. Historical cases with SMEs annotating the reasoning. Workable when live data is not available, and it tends to create more work later.
3. Synthetic data. Acceptable for a first prototype only. Prefer sanitized, masked historical data over anything invented.

**Do not spend SME time hand-picking and exporting cases.** Their time is worth more reviewing agent output, marking errors, and writing plain-text feedback. Each correction they make becomes a new eval case.

**Agree the test-case schema before collecting anything.** One schema for inputs and expected answers, used for expert-written and historical cases alike. A schema improvised for the first handful of cases usually has to be redone. Ask the SMEs for about five written cases in week one, so the schema is tested against real examples and they know the format, the count, and the deadline for the rest.

**Closed cases are ground truth already.** Each one holds the input and the decision a person made. When the agent runs a case, hide its resolution and everything recorded after it, or the agent can simply look the answer up.

**Give SMEs one page per case** to review: the case, the expected answer, the agent's answer, and the transcript together.

**Rules for the set**

| Rule | Why |
|---|---|
| Freeze inputs as the agent sees them, with no cleaning and no cherry-picking | A tidied input tests a world that does not exist |
| Match production proportions of common paths, edge cases, and hard variants | Otherwise the score says nothing about live performance |
| Include cases where the right move is to not act: escalate, decline, or ask | A set that only rewards acting teaches the agent to act on everything |
| Keep the rationale behind each label, not just pass or fail | Rationale is what lets you tell a wrong agent from a wrong label |
| Version and lock the set, and check for wrong cases before comparing runs | Score changes should reflect the agent, not the set |
| Keep a held-out set that is never used for hillclimbing, and check it before each release | It is the only defence against overfitting to the eval set |
| Agree how sensitive data is handled before any data moves | Retrofitting data handling is slow and sometimes impossible |
| Snapshot only the tables the process reads and writes, time-stamped, with personal data kept inside the network where required | Smaller copies get approved faster, and a dated copy keeps a case's inputs identical from one run to the next |
| Refresh the frozen copy and the cases when the business process changes | Labels describing last year's process grade the agent against the wrong answer |

Dataset size is not prescribed by the source. Size it with the user from production volume, how many distinct paths exist, and how rare the critical errors are. A critical error that occurs once in a few hundred cases needs enough cases to appear at all.

The first eval set can be much smaller than the sign-off set. Anthropic's agent-eval guidance suggests starting with 20 to 50 simple tasks drawn from real failures, because early changes move results a lot. Start there during prototyping and grow toward the golden dataset; do not wait for the full set before measuring anything.

### Graders

Turn each acceptance criterion into a grader:

- **Code-based** where the answer can be matched: a field value, a total, a classification.
- **Rubric-based** where it is a judgment call: a model scores against a rubric the SMEs drafted, and SMEs review a sample of the scores to keep it calibrated.

**Weight by the cost of the error.** In regulated work a missed error usually costs far more than a false alarm, and the grading should say so. Critical errors from Step 05 get their own graders and are reported separately from the headline accuracy number, so they are never averaged away.

**Grader practice** (from Anthropic's agent-eval guidance and practitioner eval courses, not from the FDE article)

- **Grade what changed, not what the agent said.** The transcript is the record of what the agent did and claimed. The outcome is the state of the systems afterwards. An agent can report "entry posted" when nothing posted, so where an action is involved the grader checks the system.
- **Grade the result, not the route.** Checking for an exact sequence of steps fails valid solutions. Check the path only where the path is itself a requirement, such as a mandated control step.
- **Prefer a code check wherever one is possible.** Use a model judge for what code cannot decide.
- **Keep model judges narrow.** One dimension per judge, a pass or fail verdict against a written rubric, and an "unknown" option so the judge is not forced to guess.
- **Calibrate a judge on two numbers, not one.** Against SME labels, measure separately how many true failures it catches and how many true passes it clears. Failures are usually rare, so a judge can agree with SMEs most of the time and still miss nearly every failure.
- **A case that fails on every trial is suspect.** Check the task and the grader before blaming the agent.
- **Give each trial a clean, isolated environment**, so one run cannot leak state into the next.

**Two kinds of suite.** A capability suite asks what the agent can do and starts with a low pass rate, which is what gives hillclimbing something to climb. A regression suite asks whether it still does what it used to and should sit near the top; a drop means something broke. Cases move from the first to the second once the agent handles them reliably.

### The eval harness

The harness loads cases, runs trials, runs graders, and writes results to the observability store. Name an engineer for it in week one and start it on synthetic data while access to real data is still being approved.

- It runs in the same runtime the agent will be deployed in. A score from a laptop describes a different environment, and a few hundred runs are too slow there anyway.
- Anyone on the team can run a full eval, ideally with one command. If only the author can run it, results cannot be reproduced or compared.
- During evals the agent's writes go to a log instead of real systems, and graders check that log.
- Every run records the agent version and case ID with its transcript, so a failure can be traced.
- The same harness later gates releases and runs shadow mode.

See `references/infrastructure.md` for how the harness fits with the gateway, runtime, and observability.

## Step 08: Hillclimb on the evals

Hillclimbing is refining the agent's instructions until the golden dataset meets the acceptance criteria.

**Set a budget and a stop rule before starting.** Full runs with graders get expensive. Decide the spend, the number of rounds, and what "stop" looks like: bar cleared, or no progress across a set number of rounds. Use small subsets for quick checks and full runs for changes worth confirming.

**The loop**

1. **Run the full set**, ideally several trials per case, since one run of a non-deterministic system is one sample. Where users expect the same answer every time, also report the share of cases that pass on every trial, since an average hides a case that passes two times in three.
2. **Read the traces.** SMEs look at outputs, tool calls, reasoning, and intermediate results. The final answer alone does not say why it failed.
3. **Cluster the failures.** Group them by failure mode. Fix the most common mode first, not the case someone raised most recently.
4. **Check the label before the agent.** Sometimes the ground truth is wrong: a case labelled "approve" may be stale because the policy changed last quarter. A wrong label is a dataset fix and a version bump, not a prompt change.
5. **Patch** the prompt, a tool, or a skill. Make the smallest change that addresses the cluster.
6. **Rerun the full set** to confirm the improvement and catch regressions.

Ship versioned releases so every result traces back to a version.

Once transcripts are being collected at volume, a second agent can do the first half of this loop: read transcripts, find the failure modes that recur, and turn the important ones into evals. Keep the holdout outside that loop too.

**What to patch, by symptom**

| Symptom | Usually fix |
|---|---|
| The agent lacks a fact or a rule | Knowledge or the skill |
| It has the rule and applies it wrongly | The skill's wording, with the reasoning explained |
| It calls the wrong tool, or the right tool badly | The tool's description, inputs, or output format |
| It gets the answer and formats it wrongly | The output spec, or move formatting into code |
| The grader fails good outputs | The grader |

**Never tune on the held-out set.** Look at it before each release and nowhere else. If its score trails the hillclimbing set by a wide margin, the agent has been fitted to the eval, and the fix is broader cases, not more patches.

Where workflows are available and there are more failed cases than one read can hold, `workflows/cluster-failures.js` reads every failed trace in parallel, checks suspect labels against the current SOP, ranks clusters by error cost, and proposes a patch for the top few. It proposes only. Applying a patch is a separate, human-approved step (see `references/dynamic-workflows.md`).

## Step 09: Set up the production environment

Once the bar is cleared, promote the stack:

- [ ] MCP servers, containers, and runtime deployed to production
- [ ] Each tool repointed to production systems with production credentials
- [ ] Integrated with the surrounding systems: case management, ticketing, document stores
- [ ] The trigger implemented: schedule, upstream event, or user request
- [ ] The agent UI deployed for users and reviewers
- [ ] Agent identity, access controls, and entitlements implemented as the acceptance criteria state them

**Smoke test:** confirm the agent can reach every tool and complete one case end to end. This is a wiring check, not an evaluation.

**Promotion should not change the agent.** If eval and production share one gateway and one runtime, promotion is a different credential and a different route. If the agent's code or configuration has to change to go live, what was evaluated is not what is being deployed; fix the platform instead of patching the agent.

**Load test before the first production run.** Estimate peak agent load, confirm each system's rate limits with its owner, and test bursts and retries against a replica. Confirm the egress proxy allows every host the agent calls.

## Step 10: Run in production shadow mode

The agent runs on live cases beside the current process, and nothing acts on its output.

- SMEs grade the agent and the current process on the same rubric. Grading only the agent hides how often the existing process is wrong too.
- Agent errors go into the golden dataset, and hillclimbing continues.
- Shadow mode builds confidence, measures real cost and latency per case, and finds integration problems test environments miss.
- Start it as early as possible, and keep snapshotting live cases into the static eval set.

The source gives no duration. Set it with the approvers from case volume and cycle: long enough to cover the periodic peaks the process has (a month-end, a quarter-end) and to see the rare paths at least a few times. Write the exit condition into the shadow plan before starting, for the same reason the acceptance bar is locked early.

Shadow results are the main evidence for Step 11. Keep them tied to the release version that produced them.
