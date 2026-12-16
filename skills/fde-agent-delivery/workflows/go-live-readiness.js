export const meta = {
  name: 'fde-go-live-readiness',
  description: 'Audit go-live evidence against the locked acceptance criteria, challenge every pass, check operational readiness, and draft the decision record',
  phases: ['Load criteria', 'Gather evidence', 'Challenge passes', 'Check operational readiness', 'Draft decision record'],
}

// TEMPLATE. Copy into the engagement folder and adapt before running.
// args: { criteriaPath, evidenceDir, releaseVersion?, opsDocsPath?, outputPath? }
// The output is a draft and a mechanical recommendation. The decision belongs to the named decision owner.
// See references/dynamic-workflows.md for the argument table.

const input = args || {}
if (!input.criteriaPath) throw new Error('args.criteriaPath is required: the locked acceptance criteria')
if (!input.evidenceDir) throw new Error('args.evidenceDir is required: eval reports, shadow results, grading sheets')

const outputPath = input.outputPath || 'fde/go-live-record-draft.md'
const release = input.releaseVersion
  ? `The release candidate is version ${input.releaseVersion}. Evidence produced by any other version does not count; say so if that is all there is.`
  : 'No release version was supplied. Record which version each piece of evidence came from.'
const opsDocs = input.opsDocsPath
  ? `Operational documents (runbook, rollout plan, training material) are under ${input.opsDocsPath}.`
  : `No separate operations folder was supplied; look for runbooks, rollout plans, and training material under ${input.evidenceDir}.`

const strings = { type: 'array', items: { type: 'string' } }

const criteriaSchema = {
  type: 'object',
  required: ['criteria', 'locked', 'lock_note'],
  properties: {
    locked: { type: 'boolean' },
    lock_note: { type: 'string' },
    criteria: {
      type: 'array',
      items: {
        type: 'object',
        required: ['id', 'category', 'statement', 'measure'],
        properties: {
          id: { type: 'string' },
          category: {
            type: 'string',
            enum: ['accuracy', 'critical_error', 'human_checkpoint', 'entitlement', 'interaction', 'business_metric', 'other'],
          },
          statement: { type: 'string' },
          measure: { type: 'string' },
          threshold: { type: 'string' },
        },
      },
    },
  },
}

const evidenceSchema = {
  type: 'object',
  required: ['id', 'status', 'measured', 'evidence_refs', 'notes'],
  properties: {
    id: { type: 'string' },
    status: { type: 'string', enum: ['met', 'not_met', 'no_evidence'] },
    measured: { type: 'string' },
    evidence_refs: strings,
    notes: { type: 'string' },
  },
}

const challengeSchema = {
  type: 'object',
  required: ['id', 'holds', 'reason'],
  properties: {
    id: { type: 'string' },
    holds: { type: 'boolean' },
    reason: { type: 'string' },
  },
}

const opsSchema = {
  type: 'object',
  required: ['items'],
  properties: {
    items: {
      type: 'array',
      items: {
        type: 'object',
        required: ['item', 'status', 'evidence'],
        properties: {
          item: { type: 'string' },
          status: { type: 'string', enum: ['in_place', 'missing', 'unclear'] },
          evidence: { type: 'string' },
        },
      },
    },
  },
}

const reportSchema = {
  type: 'object',
  required: ['reportPath', 'summary'],
  properties: { reportPath: { type: 'string' }, summary: { type: 'string' } },
}

phase('Load criteria')
const loaded = await agent(
  `Read the acceptance criteria at ${input.criteriaPath} and return each criterion separately, with a stable id, its category, ` +
    'the statement as written, how it is measured, and the threshold if one is stated. Do not paraphrase thresholds. ' +
    'Set locked to true only if the document records that the criteria were locked, and put the date and approver (or their absence) in lock_note. ' +
    'Do not modify any file.',
  { schema: criteriaSchema, label: 'load criteria' },
)
if (!loaded) throw new Error('The criteria loader did not return a result')
const criteria = loaded.criteria
log(`${criteria.length} criteria; locked: ${loaded.locked}`)

phase('Gather evidence')
const evidence = (
  await pipeline(criteria, criterion =>
    agent(
      `Find the evidence for one go-live acceptance criterion in ${input.evidenceDir}. ${release}\n\n` +
        `Criterion:\n${JSON.stringify(criterion, null, 2)}\n\n` +
        'Search eval reports, held-out results, shadow-mode comparisons, and SME grading sheets. Report the measured value exactly as the evidence states it, ' +
        'and list the files it came from. Status is met only if evidence shows the threshold was reached; not_met if evidence shows it was missed; ' +
        'no_evidence if nothing measures it. Never infer a pass from the absence of failures. Do not modify any file.',
      { schema: evidenceSchema, label: criterion.id },
    ),
  )
).filter(Boolean)

phase('Challenge passes')
const passes = evidence.filter(item => item.status === 'met')
const challenges = (
  await pipeline(passes, item => {
    const criterion = criteria.find(entry => entry.id === item.id)
    return agent(
      'A reviewer says this go-live criterion is met. Try to show it is not. ' +
        `${release} Evidence lives in ${input.evidenceDir}.\n\n` +
        `Criterion:\n${JSON.stringify(criterion, null, 2)}\n\nTheir finding:\n${JSON.stringify(item, null, 2)}\n\n` +
        'Check: does the cited evidence measure this criterion or something adjacent? Does it grade what changed in the systems, or only what the agent reported doing? Does it come from the held-out set or shadow mode, ' +
        'or only from the set the agent was tuned on? Was it produced by the release candidate? Is the sample large enough to mean anything for a rare error? ' +
        'Does the threshold in the evidence match the criterion as written? Set holds to true only if the pass survives all of that. Do not modify any file.',
      { schema: challengeSchema, label: `challenge ${item.id}` },
    )
  })
).filter(Boolean)

const failedChallenge = {}
for (const challenge of challenges) {
  if (!challenge.holds) failedChallenge[challenge.id] = challenge.reason
}

const rows = criteria.map(criterion => {
  const found = evidence.find(item => item.id === criterion.id)
  if (!found) {
    return { ...criterion, status: 'no_evidence', measured: '', evidence_refs: [], notes: 'The evidence agent did not return a result.' }
  }
  if (failedChallenge[criterion.id]) {
    return { ...criterion, ...found, status: 'not_met', notes: `Pass overturned on challenge: ${failedChallenge[criterion.id]}` }
  }
  return { ...criterion, ...found }
})

phase('Check operational readiness')
const ops = await agent(
  `Check whether operations are ready for this agent to go live. ${opsDocs}\n\n` +
    'Report on each of these, with the document and passage that shows it: ' +
    '(1) a single named go-live decision owner; (2) a named owner for the agent after go-live; ' +
    '(3) a rollback trigger that names a metric, a threshold, a window, and the action, so the on-call person can act without a meeting; ' +
    '(4) a cutover plan that covers in-flight cases; (5) a human review plan and the evidence that would let it shrink; ' +
    '(6) user training on what the agent does and does not do, how to escalate, and how to override; ' +
    '(7) a runbook; (8) governance or control documents updated to describe the new process; ' +
    '(9) a failure can be traced to a stored transcript and a named agent version; ' +
    '(10) a load test against each live system\'s rate limits was run before production. ' +
    'Use in_place only when a document shows it. A plan to do it later is missing. Do not modify any file.',
  { schema: opsSchema, label: 'operations' },
)
const opsItems = ops ? ops.items : []

const unmet = rows.filter(row => row.status !== 'met')
const opsGaps = opsItems.filter(item => item.status !== 'in_place')
const recommendation =
  loaded.locked && unmet.length === 0 && ops && opsGaps.length === 0 ? 'go' : 'no_go'
log(`Recommendation: ${recommendation} (${unmet.length} criteria open, ${opsGaps.length} operations gaps)`)

phase('Draft decision record')
const report = await agent(
  `Write a draft go-live decision record to ${outputPath} from the data below.\n\n` +
    `Open with the mechanical recommendation, which is "${recommendation}", and one sentence on why. ` +
    'The rule: go only if the criteria were locked before the results, every criterion is met and survived challenge, and every operations item is in place. ' +
    'Then: (1) a table of every criterion with threshold, measured value, status, and evidence files; (2) passes that were overturned and why; ' +
    '(3) operational readiness, item by item; (4) what would have to change for a go, each with a suggested owner role; ' +
    '(5) a sign-off block with blank lines for the decision owner, business sponsor, and governance stakeholders. ' +
    'State that this is a draft prepared for the decision owner and that the decision is theirs. ' +
    'If the criteria were not locked, say that a bar set after results is not a gate and that the approvers need to confirm it formally.\n\n' +
    `Criteria locked: ${loaded.locked} (${loaded.lock_note})\n` +
    `Criteria:\n${JSON.stringify(rows, null, 2)}\n` +
    `Operations:\n${JSON.stringify(opsItems, null, 2)}`,
  { schema: reportSchema, label: 'draft record' },
)

return {
  recommendation,
  criteria_locked: loaded.locked,
  criteria_total: rows.length,
  criteria_open: unmet.map(row => ({ id: row.id, status: row.status })),
  operations_gaps: opsGaps.map(item => item.item),
  operations_checked: Boolean(ops),
  reportPath: report ? report.reportPath : null,
  summary: report ? report.summary : 'The writer failed; the structured result above stands on its own.',
}
