# The production stack and what to request in week one

This file cuts across the thirteen steps. Read it when the question is what the agent needs around it, who to ask for it, or why a build is stuck waiting. It feeds the readiness check in Step 01, the platform design in Step 04, the eval setup in Step 07, and promotion in Step 09.

Contents: why this comes first, whether the full stack is needed, the stack and the week-one asks in one table, design rules, week-one checks, common failures, the self-improving loop.

## Why this comes first

Enterprise agent builds are held up by what surrounds the agent far more often than by the agent. Anthropic's FDEs report that the infrastructure is usually not there when work begins, and that single items such as data access or production MCP servers have taken months on real projects. Each piece belongs to a different team, so the waits add up unless every request goes out at once, in the first week, in parallel with discovery.

An agent is production-ready when three things are true: it reaches every system through one governed route, every run leaves a transcript, and there are good eval results on realistic business data.

## Is the full stack needed?

Match the infrastructure to the solution type chosen in Step 01. Building all of it for something lighter is its own way to lose months.

| Situation | Enough for now |
|---|---|
| Still deciding whether the use case is worth it | A prototype on mock data, shown quickly. A working demo persuades other teams better than a diagram |
| One model call, no tools | A spreadsheet of inputs and expected outputs, and a short script |
| Reading static documents only | An existing agentic product |
| Looking for an early win where security and compliance risk is low | Scheduled tasks or a simple workflow |
| A multi-step agent acting on live systems | The full stack below |

**Value before platform.** Do not design a complete platform ahead of any use case. Choose a few real use cases, and let them decide and prove the platform work. This sits alongside Step 04's preference for a shared platform: build the shared pieces through the first use cases, not before them.

## The stack and the week-one asks

| Component | What to ask for in week one | Ask | Usually slowed by | Without it |
|---|---|---|---|---|
| Production data access | Read-only access to the input and output data sources | Business unit IT or the central platform team | Approvals and sign-offs | Nothing realistic to evaluate on |
| Backend access and capacity | API access to each live system, its connection and rate limits, and a replica to load test against | Each system's owner | Exposing an API; provisioning the replica | No tool to call in production, or limits sized for a person clicking that fail under concurrent agent calls |
| Test-case schema and data intake | An agreed schema for inputs and expected answers, and five expert-written cases to start | Business sponsor, SMEs, data governance, system owners | SME availability; data sign-off | SMEs cannot write strong cases, labelling loses to day-to-day work, and the agent waits to be evaluated |
| MCP gateway | One authenticated endpoint in front of all systems, with separate service identities and routes for eval and production | Platform and security | Authentication design; network paths to private systems | Every system becomes its own integration and its own review, and promotion means rewiring each one |
| Agent runtime | A sandboxed container environment plus whatever starts and manages runs | Platform and security | Security review of the sandbox and its outbound access | Runs on a laptop: slow, not reproducible, and scored in an environment that is not the deployed one |
| Observability | Approved transcript storage, a policy on who may view transcripts and for how long, and where it is hosted | Compliance and platform | Deciding how sensitive transcripts are; deployment approval | A failure cannot be explained or fixed, and SMEs have nowhere to review the work |
| Evaluation harness | A named engineer with time to build the runner and the first graders | The team building the agent | No dedicated engineering time | Runs by hand, results pasted into a spreadsheet, and no two runs comparable |
| Release pipeline | Tagged agent versions run the regression suite and are promoted only if they meet the thresholds | The team building the agent, with platform | Usually the last thing built | Changes reach production without a regression check |
| Security and compliance requirements | A written list of security, privacy, and audit requirements before design starts | Security, compliance, audit | The requirements live across several teams | Design gets redone when a requirement surfaces late |

Track these in the engagement's `STATE.md`. Start the evaluation harness on synthetic data while the rest is being provisioned, so it is ready when real data arrives.

**Ownership in one line:** the agent team owns the harness and observability; system owners own the MCP servers and capacity for their systems; security and data governance own access and retention; the business owns the test set and SME review time.

## Design rules

- **One route, two credentials.** Eval and production use the same gateway and the same runtime. The agent holds one gateway address and a different credential per environment, and the credential decides the route: a frozen copy for evals, live systems for production. Moving to production should not require changing the agent.
- **The gateway does the governing.** It checks identity, authorizes each tool, and logs every call and response. The same gateway can serve other AI tools in the company.
- **Secrets stay in the vault.** The runtime fetches credentials at startup. They never appear in agent code or configuration.
- **Same runtime everywhere.** Pin the harness version, set resource limits, and send outbound traffic through the company's egress proxy, which has to allow each host the agent calls.
- **Eval writes go to a log.** During evals the agent's changes are recorded instead of applied, and graders check that log.
- **Hide the answer.** Every closed case is a worked example: the input and the decision a person made. When the agent runs a case, hide its resolution and everything recorded after it.
- **Frozen, time-stamped copies.** Snapshot only the tables the process reads and writes. Agree how often copies are taken and who may see them, and keep personal data inside the customer's network where that is required.
- **Agree the schema before collecting.** A schema improvised for the first five cases usually has to be redone. Use one schema for expert-written and historical cases.
- **Size for agent load.** Estimate the peak: cases times trials times calls per run. A hundred cases at five trials each is already five hundred runs, too many to run one after another on a laptop. Talk to each system owner and load test on a replica before the first production run.
- **Transcripts are sensitive data.** Store every transcript with the agent version and test-case ID in searchable storage, hosted inside the network, behind single sign-on, with retention and access set by compliance.
- **Make SME review one page.** Show the case, the expected answer, the agent's answer, and the transcript together.

## Week-one checks

Ask these at kickoff and again before Step 09. A "no" is a request to file, not a reason to stop.

1. Can the agent read realistic data without touching production?
2. Does a test case run today get the same inputs it would have got a week ago?
3. Could the agent move to production with no change to the agent itself?
4. Can someone other than the author run a full eval, ideally with one command?
5. Is there an approved, network-reviewed place to deploy?
6. Can last week's failure be traced to a transcript and an agent version?
7. Do the SMEs know how many cases to write, in what format, and by when?
8. Are the security and compliance requirements written down?
9. Is the capacity of each live system known?

## Common failures

- Connecting each system directly, each with its own credentials and review
- Evaluating in an environment that differs from the deployed one
- Evals only the author can run
- Letting the agent see the resolution or later records
- Hillclimbing with no holdout set
- Labelled data left untouched after the business process changed

## Later: the self-improving loop

Once transcripts are being collected, a second agent can read them, find the failure modes that recur across many runs, turn the important ones into evals, and tune the first agent against them. Keep some evals outside that loop as a holdout, or there is no way to tell improvement from overfitting. `workflows/cluster-failures.js` is the human-gated version of the first half of this loop.
