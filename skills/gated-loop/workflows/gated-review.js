export const meta = {
  name: 'gated-review',
  description: 'Review finished work through several lenses, try to disprove every serious finding, then have the final reviewer return one verdict',
}

// args: { brief, lenses?: [{ name, look_for }] }   brief is the full output of `gate.py brief`
const input = args || {}
if (!input.brief || !input.brief.includes('DECIDE EACH OF THESE')) throw new Error('args.brief must be the output of `gate.py brief`')
const text = { type: 'string' }
const lenses = input.lenses || [
  { name: 'meets the goal', look_for: 'anything the goal or a decision asks for that is missing, partial or only appears to work. Run the real thing.' },
  { name: 'correctness', look_for: 'wrong results on inputs a hurried builder skips: empty, huge, repeated, concurrent, malformed. Recompute key results another way.' },
  { name: 'what else broke', look_for: 'callers, stored data, permissions, configuration and error paths affected by the change.' },
  { name: 'tests that mean it', look_for: 'tests that would still pass if the feature were removed, mocks that hide the real connection, loosened expectations, and code written to satisfy a check.' },
]

phase('Look for problems')
const found = (await pipeline(lenses, lens =>
  agent(`${input.brief}\n\nIgnore the JSON shape above for now. You are one of several reviewers. Yours is: ${lens.name}. Look for ${lens.look_for} ` +
    'Report only problems you confirmed by running or reading, and say how to see each one.', {
    label: lens.name, model: 'opus', effort: 'medium', disallowedTools: ['Edit', 'Write'],
    schema: {
      type: 'object', required: ['findings', 'tried'],
      properties: {
        findings: { type: 'array', items: { type: 'object', required: ['severity', 'where', 'what', 'repro'],
          properties: { severity: { type: 'string', enum: ['blocker', 'major', 'minor'] }, where: text, what: text, repro: text } } },
        tried: { type: 'array', items: text },
      },
    },
  }).then(result => result && { lens: lens.name, ...result }),
)).filter(Boolean)
const serious = found.flatMap(f => f.findings.filter(x => x.severity !== 'minor').map(x => ({ ...x, lens: f.lens })))
log(`${serious.length} serious findings from ${found.length} of ${lenses.length} reviewers`)

phase('Try to disprove')
const checked = (await pipeline(serious, finding =>
  agent(`Another reviewer reports this problem:\n${JSON.stringify(finding)}\n\nTry to show it is wrong: reproduce it exactly, read the surrounding code, and look for a reason it cannot happen. ` +
    'Set real to true only if you saw it happen or traced it fully. Change nothing in the project.', {
    label: finding.what.slice(0, 40), model: 'sonnet', effort: 'high', disallowedTools: ['Edit', 'Write'],
    schema: { type: 'object', required: ['real', 'evidence'], properties: { real: { type: 'boolean' }, evidence: text } },
  }).then(result => ({ ...finding, real: result ? result.real : null, evidence: result ? result.evidence : 'not checked' })),
)).filter(Boolean)

phase('Verdict')
const verdict = await agent(
  `${input.brief}\n\nOther reviewers looked first. Their findings, each then challenged by a second agent (real: null means nobody could check it):\n${JSON.stringify(checked)}\n` +
  `What they tried: ${JSON.stringify(found.map(f => ({ lens: f.lens, tried: f.tried })))}\n` +
  `Lenses that did not report: ${lenses.length - found.length}\n\n` +
  'You are the final reviewer. These are leads, not conclusions. Check the serious ones yourself, look for what all of them missed, and decide. Use gated-reviewer as the reviewer name.', {
    label: 'final reviewer', model: 'fable', effort: 'high', disallowedTools: ['Edit', 'Write'],
    schema: {
      type: 'object', required: ['reviewer', 'version', 'gates', 'defects'],
      properties: {
        reviewer: text, version: text,
        gates: { type: 'array', items: { type: 'object', required: ['id', 'result', 'evidence'], properties: { id: text, result: { type: 'string', enum: ['PASS', 'FAIL', 'UNCHECKED'] }, evidence: text } } },
        defects: { type: 'array', items: { type: 'object', required: ['severity', 'gate', 'where', 'what', 'repro'], properties: { severity: { type: 'string', enum: ['blocker', 'major', 'minor'] }, gate: text, where: text, what: text, repro: text } } },
      },
    },
  })
return { verdict, minor: found.flatMap(f => f.findings.filter(x => x.severity === 'minor')).slice(0, 5), disproved: checked.filter(x => x.real === false).length }
