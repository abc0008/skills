# Eval plan: [use case name]

Acceptance criteria version: [n], locked [date or "not yet"]

## Golden dataset

| Item | Decision |
|---|---|
| Source | production snapshot / annotated historical cases / synthetic (first prototype only) |
| Period covered | |
| Systems snapshotted | |
| Served to the agent through | [mock MCP servers matching production] |
| Sensitive data handling, agreed with | [who, when] |
| Size | [agreed with the DRI; reasoning: volume, number of paths, rarity of critical errors] |
| Version | |

**Mix versus production**

| Path or case type | Share in production | Share in dataset |
|---|---|---|
| Common path | | |
| [edge case] | | |
| [hard variant] | | |

**Rules check**

- [ ] Inputs frozen as the agent sees them, with no cleaning or cherry-picking
- [ ] Proportions match production
- [ ] Each label has its rationale stored
- [ ] Set is versioned and locked; wrong cases are checked before runs are compared
- [ ] Held-out set exists and is never used for hillclimbing
- [ ] Sensitive data handling agreed before data moved
- [ ] One test-case schema agreed before collection, used for SME-written and historical cases
- [ ] Each case's resolution, and anything recorded after it, is hidden from the agent
- [ ] Snapshots are time-stamped and limited to the tables the process uses

## Eval harness

Built by: [named engineer]

- [ ] Runs in the same runtime the agent will be deployed in
- [ ] Anyone on the team can run a full eval, ideally with one command
- [ ] Agent writes go to a log during evals, and graders check the log
- [ ] Every run stores its transcript with agent version and case ID
- [ ] SME review page shows case, expected answer, agent answer, and transcript together

Held-out set: [size, location, who can see it]

## Graders

| Criterion ID | Grader type | What it checks | Weight (error cost) | Calibrated by |
|---|---|---|---|---|
| A1 | code | | | |
| C1 | code or rubric | | | SME sample review |

Critical errors are reported on their own line in every run report.

**Model judge calibration** (one row per judge, measured against SME labels)

| Judge | Dimension it scores | True failures caught | True passes cleared | Sample size | Last checked |
|---|---|---|---|---|---|
| | | | | | |

**Suites**

| Suite | Purpose | Expected pass rate | Runs when |
|---|---|---|---|
| Capability | What the agent can do; cases still being climbed | low at first | each hillclimb round |
| Regression | What it must keep doing | near the top; a drop means breakage | every change, model upgrades included |

## Hillclimb budget and stop rule

- Budget: [spend, or number of full runs]
- Trials per case on a full run:
- Consistency measure (share of cases passing on every trial), where it matters:
- Subset for quick checks:
- Stop when: [bar cleared on the hillclimbing set and confirmed on held-out] or [no progress in N rounds]
- If the stop rule fires without clearing the bar: [who decides what next]

## Round log

| Round | Agent version | Dataset version | Result | Top cluster | Patch | Regressions |
|---|---|---|---|---|---|---|
| 1 | | | | | | |

## Shadow mode

- Start condition:
- Cases covered:
- Rubric (same for the agent and the current process):
- Graded by:
- Exit condition, written before starting:
- Cost and latency per case to record:
