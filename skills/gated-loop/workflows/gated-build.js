export const meta = {
  name: 'gated-build',
  description: 'Build independent slices in parallel, each in its own worktree with its own check, and have a different agent confirm each one before it is handed back',
}

// args: { goal, base, slices: [{ id, task, files, check, level, after? }], tries?: 3, decisions?, learnings? }
// base is a commit that already contains everything the slices need. Commit first.
const input = args || {}
if (!input.goal || !input.base || !Array.isArray(input.slices) || !input.slices.length) {
  throw new Error('args needs goal, base (a commit) and slices')
}
const owner = {}
for (const slice of input.slices) {
  for (const file of slice.files) {
    if (owner[file]) throw new Error(`${file} belongs to both ${owner[file]} and ${slice.id}. Give each file one owner.`)
    owner[file] = slice.id
  }
}
const waiting = input.slices.filter(s => (s.after || []).length)
const ready = input.slices.filter(s => !(s.after || []).length)
if (!ready.length) throw new Error('Every slice waits for another one')
if (waiting.length) log(`Not in this run, because they build on others: ${waiting.map(s => s.id).join(', ')}. Merge, then run them.`)

const text = { type: 'string' }
const list = { type: 'array', items: text }
const tries = input.tries || 3
const shared = `Goal of the whole project: ${input.goal}\n` +
  (input.decisions ? `Decisions already made: ${JSON.stringify(input.decisions)}\n` : '') +
  (input.learnings ? `Learned so far: ${input.learnings}\n` : '')

phase('Build')
const built = (await pipeline(ready, slice =>
  agent(`${shared}\nYour slice: ${slice.task}\nFiles you own: ${slice.files.join(', ')}. Edit nothing else.\nCheck that proves it: ${slice.check}\n\n` +
    `You are in a separate worktree. First run: git checkout -b gated/${slice.id} ${input.base}\n` +
    `Then work in cycles of change, run the check, read the output. Go up to ${tries} rounds past the first failure, and switch to a different idea when one fails twice. ` +
    'Do not edit tests or expected values to pass. Commit on that branch and return the commit. If the check still fails, commit your best version and say so.', {
    label: `${slice.id} (${slice.level})`, isolation: 'worktree',
    model: slice.level === 'hard' ? 'opus' : 'sonnet', effort: 'medium',
    schema: {
      type: 'object', required: ['branch', 'commit', 'passed', 'check_output', 'did_not_work', 'needs'],
      properties: { branch: text, commit: text, passed: { type: 'boolean' }, check_output: text, did_not_work: list, needs: list },
    },
  }).then(result => result && { ...result, slice }),
)).filter(Boolean)

phase('Confirm')
const confirmed = (await pipeline(built.filter(b => b.passed), b =>
  agent(`Someone else says this slice is done: ${b.slice.task}\nCommit: ${b.commit}, built on ${input.base}. They were allowed to edit only: ${b.slice.files.join(', ')}.\n` +
    `You are in a separate worktree. Run: git checkout --detach ${b.commit}\nRun the check yourself: ${b.slice.check}\n` +
    `Read the diff against ${input.base}. Look for files changed outside the list, tests or expected values loosened, special-casing of the check, and an obvious input it gets wrong. Change nothing.`, {
    label: `confirm ${b.slice.id}`, isolation: 'worktree', model: b.slice.level === 'hard' ? 'opus' : 'sonnet', effort: 'medium',
    schema: { type: 'object', required: ['holds', 'evidence', 'problems'], properties: { holds: { type: 'boolean' }, evidence: text, problems: list } },
  }).then(result => ({ id: b.slice.id, ...(result || { holds: false, evidence: 'the confirming agent did not finish', problems: ['unconfirmed'] }) })),
)).filter(Boolean)

const verdict = {}
for (const c of confirmed) verdict[c.id] = c
const report = built.map(b => ({ id: b.slice.id, branch: b.branch, commit: b.commit, passed: b.passed,
  confirmed: Boolean(verdict[b.slice.id] && verdict[b.slice.id].holds), problems: verdict[b.slice.id] ? verdict[b.slice.id].problems : ['its own check still fails'],
  did_not_work: b.did_not_work, needs: b.needs }))
return {
  merge: report.filter(r => r.confirmed).map(r => ({ id: r.id, commit: r.commit, branch: r.branch })),
  redo: report.filter(r => !r.confirmed),
  learnings: report.flatMap(r => r.did_not_work.map(x => `${r.id}: ${x}`)),
  not_started: waiting.map(s => s.id),
  lost: ready.length - built.length,
}
