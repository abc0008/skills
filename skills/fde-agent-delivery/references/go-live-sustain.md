# Phases 4 and 5: Go live and sustain (Steps 11-13)

Goal: a decision that is nearly mechanical, a rollout that can be reversed, and an agent somebody owns.

Contents: Step 11 Sign-off, Step 12 Rollout, Step 13 Maintain.

## Step 11: Finalize go-live sign-off

If Phase 2 and Phase 3 were done properly, go/no-go is close to mechanical: the bar was agreed in Phase 2, the evidence was gathered in Phase 3, and the decision compares one with the other. The team records the decision with its evidence and gets sign-off from the business sponsor and whichever governance stakeholders the organization requires. Use `assets/go-live-record.md`.

**What to assemble**

| For each acceptance criterion | Show |
|---|---|
| The criterion as locked, and the date it locked | That the bar predates the results |
| The measured result | From the held-out set and from shadow mode, on the release candidate version |
| The evidence | Run IDs, reports, SME grading sheets |
| Status | Met, not met, or no evidence |

"No evidence" is a no-go on that criterion, not a pass.

**The two ways this step fails**

1. **No single decision owner.** With several approvers and nobody accountable, the decision stalls. Name one person before the meeting.
2. **Operations are not ready.** No named owner for the agent, no rollback trigger, no trained team. Check also that any failure can be traced to a transcript and an agent version; without that, nobody can explain the first production incident. In regulated settings, check also that the governance documents describe the new process, since a control framework that still describes the old process is a finding waiting to happen.

**If a criterion is missed.** The choices are: keep hillclimbing, narrow the scope to the case types that pass, or have the approvers formally change the criterion. The last one is legitimate only as an explicit, recorded decision by the people who set the bar. A threshold adjusted quietly after the results came in is not a gate.

Where workflows are available, `workflows/go-live-readiness.js` gathers evidence per criterion, challenges every "met", checks operational readiness, and drafts the record. It produces a draft and a mechanical recommendation. The decision belongs to the named decision owner.

## Step 12: Plan the rollout

**Choose the shape**

| Option | Fits when |
|---|---|
| All at once | Low risk, easily reversed, uniform cases |
| Specific case types first | Shadow mode showed clear differences in performance by type. Begin with the types that did best |
| Time-boxed pilot | The organization wants a bounded trial with a review at the end |

A phased rollout that starts with the best-performing case types is the usual choice.

Autonomy is a second dial beside scope. An agent can start by drafting for a person to approve, move to acting with review after the fact, and act alone only on the case types where the evidence supports it. Widen it one step at a time as trust builds, and tie each step to evidence in the same way as the review taper below.

**Human review that shrinks.** Most regulated agents launch with a person checking some or all of the output. Review drops to smaller samples once the business and risk teams agree the evidence supports it. Write down in advance what evidence earns each reduction, so tapering is a planned step and not a negotiation. The source gives no percentages; set them with risk.

**Cutover.** Plan it before go-live, including what happens to cases already in flight under the old process.

**Rollback trigger.** Specific enough that the on-call person can act without calling a meeting. "If quality degrades" fails that test. A trigger names a metric, a threshold, a window, and the action: who switches what off, and where cases go meanwhile.

**Training.** Users need to know what the agent does and does not do, how to escalate, and how to override it. Overrides are expected and are useful signal. Say so explicitly, or people will either never override or treat each override as a defect.

**Change management.** For each user group, answer four things: why they should use it, what gets easier, what changes, and what stays with them. Skipping the last one is how adoption stalls.

## Step 13: Maintain the agent

**Name the owner before go-live.** Usually the use case's tech lead together with the SME lead. They keep current: the runbooks, the eval suite, the prompts, and the rollback procedure.

**Bring it into the release process.** Prompt changes, tool changes, and model changes go through the company's existing release process: reviewed, tested against the eval suite, rolled out in stages. A prompt edit is a production change. Where a release pipeline exists, each tagged agent version runs the regression suite automatically and is promoted only if it meets the thresholds.

**Ongoing responsibilities**

- [ ] Sampled QA on live output
- [ ] Regression evals on every change, model upgrades included
- [ ] Alerts on drift and on cost per case
- [ ] Errors reviewers find are added to the golden dataset
- [ ] Cases the agent now handles reliably move from the capability suite to the regression suite
- [ ] The frozen data copy and the test cases are refreshed when the business process changes
- [ ] SMEs periodically confirm the graders still score correctly

Evals are one layer. Production monitoring, user feedback, and periodic human review of transcripts each catch things the eval suite cannot, so keep all of them running.

**Keep the agent and the SOP in sync, in both directions.** When a procedure changes, the agent's instructions change at the same time. When SMEs settled a question during the build, that decision goes back into the SOP. An agent following last year's procedure is the standard slow failure.

**Model upgrades.** Treat a new model version like any release: run the full regression suite and the held-out set, compare cost and latency per case, stage the rollout. Do not assume a newer model clears the same bar. A maintained eval suite is what turns an upgrade into days of work instead of weeks of manual testing.

**Then loop.** The next use case starts at Step 01 on the same platform, and the durability check from triage applies to this agent as well: revisit whether it still needs to exist in its current form.
