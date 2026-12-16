# Triage scorecard: [use case name]

**Route: [BUILD / DELAY / REDIRECT / BACKLOG]**
[One sentence on why.]

AI ambition this was judged against: [one or two sentences, or "assumed: ..."]

## In one sentence each

- Trigger: [what starts a case]
- Inputs: [what the work needs, and from where]
- Done: [what the finished output is]

## Step breakdown

| # | Step | Solution type | Why |
|---|---|---|---|
| 1 | | existing product / ML model / solver / code / single call / agent / human | |

## Technical shape

| Check | Rating | Evidence or open question |
|---|---|---|
| Orchestration | yes / partial / no / unknown | |
| Judgment | | |
| Steerability | | |
| Verifiable output | | |
| Definability | | |

## Commercial shape

| Check | Rating | Evidence or open question |
|---|---|---|
| Business value | | |
| Volume and frequency | | |
| Error tolerance | | |
| Compensating controls | | |
| Durability | | |

## Ready to build

| Item | Status | Owner | Date |
|---|---|---|---|
| Systems and environments | in place / dated / missing | | |
| Process knowledge | | | |
| Data access | | | |
| People | | | |
| Security and compliance | | | |

## What has to change (Delay) / where it goes instead (Redirect) / revisit trigger (Backlog)

- [item, owner, date]

## Day-one actions

Keep the rows this solution type needs. A single model call or a document-reading task needs far fewer.

| Request | Ask | Owner |
|---|---|---|
| Production data access (read-only) | Business unit IT or central platform | |
| Backend API access, rate limits, load-test replica | Each system owner | |
| Test-case schema and first five SME-written cases | Sponsor, SMEs, data governance | |
| MCP gateway with separate eval and production identities | Platform and security | |
| Agent runtime (sandboxed container, egress reviewed) | Platform and security | |
| Transcript storage, access and retention policy | Compliance and platform | |
| Named engineer for the eval harness | Agent team | |
| Written security, privacy, and audit requirements | Security, compliance, audit | |
| SME review time held on calendars | Business DRI | |

## Open questions

1. [question] (owner: [name])
