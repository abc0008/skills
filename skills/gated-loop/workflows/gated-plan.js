export const meta = {
  name: 'gated-plan',
  description: 'Scout the code from several angles, draft competing approaches independently, then have the planner judge them and return open questions, gates and slices',
}

// args: { goal, context?, questions?: string[], drafts?: 3, replan?: boolean }
const input = args || {}
if (!input.goal) throw new Error('args.goal is required')

const text = { type: 'string' }
const list = { type: 'array', items: text }
const obj = (properties, required = Object.keys(properties)) => ({ type: 'object', properties, required })
const many = item => ({ type: 'array', items: item })

const goal = `Goal: ${input.goal}\n${input.context ? `Context: ${input.context}\n` : ''}` +
  (input.replan ? 'Read .gates/log.md and .gates/learnings.md first. Earlier approaches have levelled off, so look for a different kind of idea.\n' : '')

const questions = input.questions || [
  'Which code, data and callers does this goal touch, and what already exists that should be reused?',
  'How is this area tested and run today? Give exact commands, how long they take, and what they miss.',
  'What could break nearby? Look at callers, stored data, permissions, configuration and recent history.',
  'Which parts of the goal can be read two ways, and what in the code settles or fails to settle each?',
]

phase('Scout')
const notes = (await pipeline(questions, question =>
  agent(`${goal}\nAnswer this by reading the project. Change nothing.\n${question}\nCite file and line. Say what you could not find.`, {
    label: `scout ${questions.indexOf(question) + 1}`, model: 'sonnet', effort: 'medium',
    schema: obj({ answer: text, evidence: list, unknown: list }),
  }),
)).filter(Boolean)
log(`${notes.length} of ${questions.length} scouts reported`)

phase('Draft approaches')
const stances = [
  'the smallest change that fully meets the goal',
  'the design you would choose if this area had to last five years',
  'the approach that gives a measurable result soonest, so it can be improved from there',
  'an approach the other drafts are unlikely to consider',
].slice(0, input.drafts || 3)
const drafts = (await pipeline(stances, stance =>
  agent(`${goal}\nFindings from the code:\n${JSON.stringify(notes)}\n\nDraft one approach. Aim for ${stance}. ` +
    'Be concrete about files and interfaces. Name what would prove this approach wrong, and the cheapest experiment to find out. Change nothing.', {
    label: stance.slice(0, 40), model: 'opus', effort: 'medium',
    schema: obj({ name: text, summary: text, files: list, risks: list, cheapest_test: text }),
  }),
)).filter(Boolean)
if (!drafts.length) throw new Error('No approach was drafted')

phase('Judge')
const plan = await agent(
  `${goal}\nFindings:\n${JSON.stringify(notes)}\n\nApproaches, drafted independently:\n${JSON.stringify(drafts)}\n\n` +
  'You are the planner. Check the claims that matter against the code. Rank the approaches and combine them only where that is clearly better. ' +
  'Return at most four questions for the person, each a choice that would change the work and that the code does not settle, with the recommended option first. ' +
  'Draft gates with exact commands, how each will be shown to fail first, what it cannot see and which gate covers that. ' +
  'Split the work into slices only where no file is shared. Change nothing.', {
    label: 'planner', model: 'fable', effort: 'high',
    schema: obj({
      goal: text,
      questions: many(obj({ question: text, options: list, why_it_matters: text })),
      assumptions: many(obj({ question: text, choice: text, why: text })),
      ranked: many(obj({ name: text, why: text, first_experiment: text })),
      gates: many(obj({ kind: { type: 'string', enum: ['check', 'score', 'look', 'review', 'human'] }, claim: text, run: text, fails_first: text, blind_spot: text, covered_by: text }, ['kind', 'claim'])),
      slices: many(obj({ id: text, task: text, files: list, check: text, level: { type: 'string', enum: ['hard', 'routine'] }, after: list }, ['id', 'task', 'files', 'check', 'level'])),
      biggest_risk: text,
    }),
  })
return { plan, drafts_considered: drafts.map(d => d.name), scouts_missing: questions.length - notes.length }
