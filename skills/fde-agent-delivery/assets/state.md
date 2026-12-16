# Engagement state: [use case name]

Slug: `[use-case-slug]`
Business DRI: [name]
Go-live decision owner: [name]
Agent owner after go-live: [name, or "not named yet"]
Last updated: [date]

## Where we are

Current step: [01-13 and name]
Next gate: [what has to be true to move on]

## Artifacts

| Artifact | Path | Status |
|---|---|---|
| Triage scorecard | `fde/[slug]/triage-scorecard.md` | not started / draft / reviewed |
| ARD | `fde/[slug]/ard.md` | |
| Acceptance criteria | `fde/[slug]/acceptance-criteria.md` | draft / agreed / LOCKED on [date] |
| Eval plan | `fde/[slug]/eval-plan.md` | |
| Golden dataset | [location], version [n] | |
| Failure clusters | `fde/[slug]/failure-clusters.md` | round [n] |
| Shadow plan and results | | |
| Go-live record | `fde/[slug]/go-live-record.md` | |
| Rollout plan and runbook | | |

## Week-one requests (the long poles)

File all of these in week one, in parallel. Drop rows a lighter solution type does not need. Detail in `references/infrastructure.md`.

| Request | Ask | Owner | Requested | Expected | Status |
|---|---|---|---|---|---|
| Production data access (read-only) | Business unit IT or central platform | | | | |
| Backend API access, rate limits, load-test replica | Each system owner | | | | |
| Test-case schema and first five SME-written cases | Sponsor, SMEs, data governance | | | | |
| MCP gateway with separate eval and production identities | Platform and security | | | | |
| Agent runtime (sandboxed container, egress reviewed) | Platform and security | | | | |
| Transcript storage, access and retention policy | Compliance and platform | | | | |
| Named engineer for the eval harness | Agent team | | | | |
| Written security, privacy, and audit requirements | Security, compliance, audit | | | | |
| SME review time held on calendars | Business DRI | | | | |

## Open questions

| # | Question | Owner | Needed by |
|---|---|---|---|
| 1 | | | |

## Decisions log

| Date | Decision | Decided by |
|---|---|---|
| | | |
