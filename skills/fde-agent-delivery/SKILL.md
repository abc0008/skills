---
name: fde-agent-delivery
description: Forward-deployed-engineer (FDE) playbook for taking an AI agent from idea to production - triage whether a use case is agent-shaped and ready to build, run discovery and write the Agent Requirement Document (ARD), design architecture, platform and acceptance criteria, build golden-dataset evals and hillclimb on them, run shadow mode, get go-live sign-off, then roll out and maintain. Use this whenever the user wants to scope, prioritize, design, evaluate, productionize or get sign-off for an AI agent or agentic process - "should this be an agent?", ranking a backlog of AI use cases, drafting an ARD, setting acceptance criteria, building or debugging evals, go/no-go readiness, rollout or ownership planning, what infrastructure to request from IT, platform and security, or "act as an FDE" - even if they never say FDE. Bundles dynamic workflow templates for the fan-out stages (backlog triage, ARD red-team, eval failure clustering, go-live evidence audit).
---

# FDE Agent Delivery

Work the way a forward deployed engineer does when an enterprise says "we want an agent for this": decide whether it should be an agent at all, pin down the work and the bar, prove it on real cases, and hand it to an owner in production.

The method is the build loop Anthropic's FDE team published (five phases, thirteen steps; see Source). This skill turns it into routing, checklists, templates, and workflow scripts.

Keep one premise in mind throughout. A working prototype takes days. Production takes far longer, and the gap is rarely the agent itself. It is data access, expert time, environments, security review, and sign-off. So the job is less "build the agent" and more "surface the slow things on day one and keep the bar from moving."

## Start by locating the work

Do not march through thirteen steps. Find where the user is, do that step well, and name whatever upstream is missing.

1. **Check for an engagement folder.** If `fde/<use-case-slug>/STATE.md` exists in the working directory, read it first. It says which artifacts exist and which gates are passed. If there is none and the work will span more than one sitting, create it from `assets/state.md`.
2. **Match the request to a step** with the table below. A request can touch two steps; start with the earlier one.
3. **Read only that step's reference file.** Each one covers a phase and is organized by step.
4. **Produce the artifact**, saved under `fde/<use-case-slug>/` unless the user names another place, and update `STATE.md`.

| The user is asking about | Step | Read | Artifact |
|---|---|---|---|
| "Should this be an agent?", which idea first, a list of use cases | 01 Prioritize | `references/prioritize.md` | Triage scorecard and a route |
| Scoping, SME notes, SOPs, how the work is done today | 02 Discover | `references/discover-design.md` | ARD, started on day one |
| How the agent should work: triggers, tools, escalation, sub-agents | 03 Architecture | `references/discover-design.md` | Target-state process and agent design |
| Where it runs: MCP servers, runtime, hosting | 04 Platform | `references/discover-design.md` | Platform design |
| "What is good enough?", targets, what sign-off needs | 05 Acceptance criteria | `references/discover-design.md` | Criteria, agreed in writing, then locked |
| A first working version: prompt, skills, tools, knowledge | 06 Prototype | `references/build-evaluate.md` | Prototype and SME demo |
| How to test it: golden dataset, graders | 07 Evals | `references/build-evaluate.md` | Eval plan, dataset spec, graders |
| Failing cases, stuck scores, reading traces | 08 Hillclimb | `references/build-evaluate.md` | Failure clusters and patch plan |
| Promoting to production, credentials, triggers | 09 Prod environment | `references/build-evaluate.md` | Promotion checklist and smoke test |
| Running beside the current process | 10 Shadow mode | `references/build-evaluate.md` | Shadow plan and comparison |
| "Are we ready?", go/no-go | 11 Sign-off | `references/go-live-sustain.md` | Decision record |
| Pilot, phasing, training, rollback | 12 Rollout | `references/go-live-sustain.md` | Rollout plan |
| Ownership, drift, model upgrades, a changed procedure | 13 Maintain | `references/go-live-sustain.md` | Maintenance runbook |

It is a loop, not a line. Each new use case restarts at Step 01 on the same platform, which is why Step 04 pushes for one shared platform instead of one per agent.

One reference cuts across the steps: `references/infrastructure.md`. Read it when the question is what the agent needs around it (data access, gateway, runtime, observability, eval harness, release pipeline), who to ask for each piece, or why a build is stuck waiting. It holds the week-one request list, and it also says when a lighter setup is enough.

### When the user jumps ahead

People arrive mid-stream, and refusing to help until they backfill paperwork is not useful. Do the work they asked for. Then say plainly which upstream artifact is missing and what that costs them. The gates that matter:

| Before | There should be | Without it |
|---|---|---|
| Phase 2 (discovery) | A Build route from triage | A team gets staffed on something code or a single model call would have handled |
| Step 06 (build) | An ARD the business DRI has reviewed, and acceptance criteria agreed in writing | The build has no spec, and "done" is whatever the last reviewer says |
| Steps 09-10 (production testing) | Criteria locked, and the bar cleared on the golden set including the held-out cases | The bar moves once results arrive, which is a common reason go-lives slip |
| Step 11 (go-live) | Shadow-mode evidence, one decision owner, a named agent owner, a rollback trigger | The decision stalls, or the agent ships with nobody to run it |

## Hold the line on these

Each of these exists because teams reliably get it wrong under schedule pressure.

- **Rule out cheaper answers first.** An existing product, an ML model, a solver, plain code, or one model call each beat an agent where they fit. Most real processes mix solution types, so split the process into steps and assign each one. Fully deterministic work should be code.
- **Start the slow things in week one.** Data access, system capacity, the gateway, the runtime, transcript storage, and the security requirements each belong to a different team, and their waits add up. File every request during the readiness check, in parallel with discovery, using the list in `references/infrastructure.md`. Finding a blocker the week before go-live is the failure this whole method is built to prevent.
- **Size the infrastructure to the solution.** A single model call needs a spreadsheet and a script, not a platform. Build shared platform pieces through the first real use cases, not ahead of them.
- **Agree the bar before the results exist.** Targets can be adjusted after early experiments, then they lock before production testing. A threshold chosen after seeing the scores is a description of the agent, not a gate.
- **Real cases over synthetic ones.** Synthetic data is fine for a first prototype and misleading after that. Evals come from production snapshots, frozen exactly as the agent would see them.
- **Fix the most common failure, not the most recent one.** Cluster failures, patch the biggest cluster, rerun the full set. Before patching, check whether the label is the thing that is wrong.
- **One owner per decision and per risk.** A single business DRI settles disputes. Every risk in the ARD has a name beside it. Every go-live has one decision owner.
- **Do not invent the numbers.** The sources suggest where a first eval set can start, and nothing more: no accuracy thresholds, sign-off dataset sizes, shadow durations, or review percentages, because those depend on the use case and its risk. Get them from the user, their DRI, or their risk team. Where a template offers a starting value it is labelled "default"; present it as a proposal to confirm, never as a standard.

## Dynamic workflows

Four stages of this loop are fan-out problems: many items, the same judgment applied to each, and results worth cross-checking. Where the session has dynamic workflows (a `Workflow` tool, as in Claude Code), run those stages as workflows so the orchestration lives in a script and only the result returns to the conversation.

| Stage | Template | Shape | Worth it when |
|---|---|---|---|
| 01 Triage a backlog | `workflows/triage-backlog.js` | Score every use case, then adversarially challenge each Build verdict, then rank | More than about eight use cases |
| 02-05 Pressure-test the ARD and criteria | `workflows/ard-redteam.js` | Five reviewer lenses in parallel, each finding verified against the document, then one ranked gap list | Before the criteria lock |
| 08 Cluster eval failures | `workflows/cluster-failures.js` | One agent per failed trace, suspect labels checked, clusters ranked by error cost, patch proposed for the top few | More failed cases than fit in one read, roughly fifteen or more |
| 11 Audit go-live evidence | `workflows/go-live-readiness.js` | Evidence gathered per criterion, every pass challenged, operations checked, mechanical go/no-go | Before the sign-off meeting |

Read `references/dynamic-workflows.md` before launching or adapting one. The rules that matter most:

- **They are templates.** Each use case has different files, rubrics, and scale. Copy the template into `fde/<use-case-slug>/workflows/`, adapt it, then run it from there.
- **A workflow cannot stop to ask the user anything.** That fits this method: every phase gate is a human decision, so run one workflow per stage and put the person between them. Never chain "cluster failures" straight into "apply patches".
- **Slice first.** Workflows use far more tokens than a conversation. Run on a small subset, check the output, then run the full set.
- **Fall back gracefully.** With no `Workflow` tool, follow the same phases with a few subagents if the user wants them, or inline in batches. Say what coverage that gives up.

For a stage with no template, design a workflow only when the user asks for one or the scale clearly calls for it. The same reference lists the patterns to build from.

## Output conventions

- Templates live in `assets/`: `triage-scorecard.md`, `ard-template.md`, `acceptance-criteria.md`, `eval-plan.md`, `go-live-record.md`, `state.md`. Copy and fill them; drop sections that do not apply instead of padding them.
- Write for the approver, not the builder. The ARD and criteria get read by business, risk, and compliance people. Plain language, current state and target state at the same level of detail so an SME can compare them line by line.
- Mark every assumption as an assumption and every unknown as a question with an owner. An ARD with visible open questions is more useful than one that reads as finished and is not.
- Lead any reply with the route, decision, or biggest gap. Then the artifact.

## Files for people

`README.md` and `docs/` are for human readers. Do not load them to do the work. When the user asks how this skill works, send `docs/skill-explainer.html`; when they want the method explained or want something to share with colleagues, send `docs/core-concepts.html`. If a reference file changes, update the matching section of those two pages so they do not drift.

## Source

Method: "How Anthropic's engineers turn ideas into AI agents" by Abby Sticha with the Anthropic FDE team, https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents. Read it for the original framing and figures. This skill is an operational adaptation. The rating scale, the working definitions of Redirect and Backlog, the symptom-to-patch table, the session and rollback mechanics, the templates, and the workflow scripts are additions and are not part of the published method.

Infrastructure: "Don't let infrastructure slow down your agent build" by Alexander Bricken, from the same Anthropic FDE series, https://claude.com/resources/articles/dont-let-infrastructure-slow-down-your-agent-build. `references/infrastructure.md` adapts it, and it informs the platform, eval harness, and promotion guidance in the other references.

Secondary sources, used only for the eval practice notes in `references/build-evaluate.md` and a few lines elsewhere: Anthropic's "Demystifying evals for AI agents" (https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) and Nicolo Tognoni's "Forward Deployed Engineering 101" series on X, which draws on that post and on Hamel Husain and Shreya Shankar's evals course. Where these and the FDE article differ, the FDE article wins.
