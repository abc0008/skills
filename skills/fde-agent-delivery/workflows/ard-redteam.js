export const meta = {
  name: 'fde-ard-redteam',
  description: 'Review an Agent Requirement Document and its acceptance criteria through five stakeholder lenses, verify each finding, and return one ranked gap list',
  phases: ['Review by lens', 'Verify findings', 'Rank and write gap list'],
}

// TEMPLATE. Copy into the engagement folder and adapt before running.
// args: { ardPath, criteriaPath?, sopPath?, outputPath?, lenses? }
// See references/dynamic-workflows.md for the argument table.

const input = args || {}
if (!input.ardPath) throw new Error('args.ardPath is required')

const outputPath = input.outputPath || 'fde/ard-redteam.md'
const documents =
  `The Agent Requirement Document is at ${input.ardPath}.` +
  (input.criteriaPath ? ` The acceptance criteria are at ${input.criteriaPath}.` : ' The acceptance criteria are inside the ARD if they exist at all.') +
  (input.sopPath ? ` The current SOP is at ${input.sopPath}.` : '')

const lenses = input.lenses || [
  {
    key: 'risk_compliance',
    role: 'a risk and compliance reviewer who has to defend this agent to an auditor',
    brief:
      'Is the critical-error list complete and specific? Are there layered controls so one missed check cannot reach the final output? ' +
      'Are entitlements no broader than the task needs? Which actions are irreversible and lack a human checkpoint? Would the governance documents still describe the process?',
  },
  {
    key: 'practitioner',
    role: 'a senior practitioner who does this work by hand today',
    brief:
      'Compare the current-state and target-state workflows step by step. Which steps were dropped or merged without saying so? ' +
      'Which edge cases that experienced staff handle are missing? What happens to a case the agent cannot handle?',
  },
  {
    key: 'platform_security',
    role: 'a platform and security engineer who has to run this',
    brief:
      'Are the source systems, credentials, and network paths named? Is the runtime sandboxed, and how are credentials handled? ' +
      'Are the tools designed around tasks, or do they mirror an API? Is sensitive data handling agreed? What does this agent need that a shared platform would not give it? ' +
      'Does the agent reach every system through one governed gateway, with eval and production separated by credential and route so that promotion does not change the agent? ' +
      'Are rate limits known for concurrent agent calls, and is a load test planned? Where are transcripts stored, who can read them, and for how long?',
  },
  {
    key: 'eval_lead',
    role: 'the person who has to build the evals',
    brief:
      'Can each acceptance criterion be measured, and by which kind of grader? Does each business metric have a baseline? ' +
      'Where does the golden dataset come from, and is it real production data? Is there a held-out set? Is it clear when the bar locks?',
  },
  {
    key: 'operations',
    role: 'the operations owner who inherits this agent after go-live',
    brief:
      'Is there one decision owner and one named agent owner? Is there a rollback trigger specific enough to act on without a meeting? ' +
      'How do users escalate and override? What happens to in-flight cases at cutover? How do the agent and the SOP stay in sync?',
  },
]

const severity = { type: 'string', enum: ['blocker', 'major', 'minor'] }

const findingsSchema = {
  type: 'object',
  required: ['lens', 'findings'],
  properties: {
    lens: { type: 'string' },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        required: ['section', 'gap', 'why_it_matters', 'severity', 'question_for_dri'],
        properties: {
          section: { type: 'string' },
          gap: { type: 'string' },
          why_it_matters: { type: 'string' },
          severity,
          question_for_dri: { type: 'string' },
        },
      },
    },
  },
}

const verifiedSchema = {
  type: 'object',
  required: ['lens', 'verified'],
  properties: {
    lens: { type: 'string' },
    verified: {
      type: 'array',
      items: {
        type: 'object',
        required: ['gap', 'status', 'evidence', 'severity', 'question_for_dri'],
        properties: {
          section: { type: 'string' },
          gap: { type: 'string' },
          status: { type: 'string', enum: ['confirmed', 'already_covered', 'not_applicable'] },
          evidence: { type: 'string' },
          severity,
          question_for_dri: { type: 'string' },
        },
      },
    },
  },
}

const reportSchema = {
  type: 'object',
  required: ['reportPath', 'blockers', 'majors', 'minors', 'summary'],
  properties: {
    reportPath: { type: 'string' },
    blockers: { type: 'integer' },
    majors: { type: 'integer' },
    minors: { type: 'integer' },
    summary: { type: 'string' },
  },
}

phase('Review by lens')
const reviews = (
  await pipeline(lenses, lens =>
    agent(
      `You are ${lens.role}. ${documents} Read them in full.\n\n` +
        `Review them from your position only. Look for: ${lens.brief}\n\n` +
        'Report gaps, not style. A gap is something missing, contradictory, or unmeasurable that would cause a problem during build, ' +
        'evaluation, sign-off, or operation. For each, cite the section, say why it matters, rate it blocker, major, or minor, ' +
        'and write the one question the business DRI would need to answer to close it. ' +
        `Set lens to "${lens.key}". If you find nothing, return an empty list instead of inventing findings. Do not modify any file.`,
      { schema: findingsSchema, label: lens.key },
    ),
  )
).filter(Boolean)

phase('Verify findings')
const withFindings = reviews.filter(review => review.findings.length > 0)
const verifiedReviews = (
  await pipeline(withFindings, review =>
    agent(
      `A reviewer raised the findings below against these documents. ${documents} Read the documents in full yourself.\n\n` +
        'Check each finding against the text. Mark it confirmed if the gap is real, already_covered if the documents do address it ' +
        '(quote where), or not_applicable if it does not apply to this use case. Put the supporting quote or section in evidence. ' +
        'Adjust severity if the reviewer over- or under-rated it. Keep the lens value unchanged. Do not add new findings. Do not modify any file.\n\n' +
        `Findings:\n${JSON.stringify(review, null, 2)}`,
      { schema: verifiedSchema, label: `verify ${review.lens}` },
    ),
  )
).filter(Boolean)

const confirmed = []
for (const review of verifiedReviews) {
  for (const finding of review.verified) {
    if (finding.status === 'confirmed') confirmed.push({ lens: review.lens, ...finding })
  }
}
log(`${confirmed.length} confirmed findings across ${verifiedReviews.length} lenses`)

if (confirmed.length === 0) {
  return {
    reportPath: null,
    blockers: 0,
    majors: 0,
    minors: 0,
    summary: 'No confirmed gaps. That means five reviewers found nothing they could verify, not that the DRI review can be skipped.',
    lenses_run: reviews.length,
  }
}

phase('Rank and write gap list')
const report = await agent(
  `Write a gap list to ${outputPath} from the confirmed findings below.\n\n` +
    'Merge findings that describe the same gap and note which lenses raised it. Order by severity, blockers first. ' +
    'For each gap give: the section, the gap in one sentence, why it matters, a suggested owner role, and the question for the DRI. ' +
    'End with the DRI questions collected into one numbered list, and a line stating that this review does not replace the DRI\'s own review. ' +
    'Return the counts after merging.\n\n' +
    `Confirmed findings:\n${JSON.stringify(confirmed, null, 2)}`,
  { schema: reportSchema, label: 'write gap list' },
)

if (!report) {
  return { reportPath: null, summary: 'The writer failed; confirmed findings are returned raw.', confirmed }
}
return { ...report, lenses_run: reviews.length }
