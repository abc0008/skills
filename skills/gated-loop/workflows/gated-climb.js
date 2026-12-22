export const meta = {
  name: 'gated-climb',
  description: 'Try several different ideas at the same time, each in its own worktree, measure them all with the same command, and return the ranking',
}

// args: { goal, base, ideas: [{ name, idea, level? }], files, measure, better: 'lower'|'higher', current, noise?, tries?: 3, learnings? }
// Use when a score has levelled off or several ideas are worth testing. The measure command must print one number last.
const input = args || {}
if (!input.goal || !input.base || !input.measure || !Array.isArray(input.ideas) || input.ideas.length < 2) {
  throw new Error('args needs goal, base (a commit), measure and at least two ideas')
}
if (input.better !== 'lower' && input.better !== 'higher') throw new Error("args.better must be 'lower' or 'higher'")
if (typeof input.current !== 'number') throw new Error('args.current must be the score to beat')
const text = { type: 'string' }
const list = { type: 'array', items: text }
const slug = name => name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40)
const names = input.ideas.map(i => slug(i.name))
if (new Set(names).size !== names.length) throw new Error('Each idea needs its own name')

phase('Try ideas')
const tried = (await pipeline(input.ideas, idea =>
  agent(`Goal: ${input.goal}\n${input.learnings ? `Learned so far: ${input.learnings}\n` : ''}Your idea: ${idea.name}. ${idea.idea}\n` +
    `Others are testing different ideas, so stay with this one and give it a fair try.\n\n` +
    `You are in a separate worktree. First run: git checkout -b gated/try-${slug(idea.name)} ${input.base}\n` +
    `Measure with: ${input.measure}\nThe score to beat is ${input.current}; ${input.better} is better. ` +
    `Edit only: ${(input.files || ['the source files this needs']).join(', ')}. Never touch the measurement, its data or the tests.\n` +
    `Work in cycles: find what limits the score, change that, measure, keep it only if it helped. Up to ${input.tries || 3} improving rounds. ` +
    'Commit your best version and return the commit. A clear negative result is useful: say what it rules out.', {
    label: idea.name, isolation: 'worktree', model: idea.level === 'routine' ? 'sonnet' : 'opus', effort: 'medium',
    schema: {
      type: 'object', required: ['commit', 'score', 'what_changed', 'learned'],
      properties: { commit: text, score: { type: ['number', 'null'] }, what_changed: text, learned: list },
    },
  }).then(result => result && { ...result, name: idea.name }),
)).filter(Boolean)

// Measured one at a time by someone else, so parallel runs do not disturb the timings.
phase('Measure again')
const ranked = []
for (const t of tried.filter(x => x.score !== null && x.commit)) {
  const m = await agent(`You are in a separate worktree. Run: git checkout --detach ${t.commit}\nThen run this three times and return the three numbers it prints last: ${input.measure}\n` +
    `Also run: git diff --stat ${input.base} ${t.commit}. Set tampered to true if the measurement, its data or any test changed. Change nothing.`, {
    label: `measure ${t.name}`, isolation: 'worktree', model: 'sonnet', effort: 'low',
    schema: { type: 'object', required: ['scores', 'tampered'], properties: { scores: { type: 'array', items: { type: 'number' } }, tampered: { type: 'boolean' } } },
  })
  if (!m || !m.scores.length) { ranked.push({ ...t, claimed: t.score, score: null, beats_current: false, note: 'could not be measured again' }); continue }
  const score = [...m.scores].sort((a, b) => a - b)[Math.floor(m.scores.length / 2)]
  const gain = input.better === 'lower' ? input.current - score : score - input.current
  ranked.push({ ...t, claimed: t.score, score, gain, beats_current: !m.tampered && gain > (input.noise || 0), note: m.tampered ? 'changed the measurement or tests' : '' })
}
ranked.sort((a, b) => (b.beats_current - a.beats_current) || ((b.gain ?? -Infinity) - (a.gain ?? -Infinity)))
const winner = ranked.find(r => r.beats_current) || null
log(winner ? `Best: ${winner.name} at ${winner.score}` : 'No idea beat the current score')
return { winner, ranked, combine_next: ranked.filter(r => r.beats_current).slice(0, 3).map(r => r.name),
  learnings: tried.flatMap(t => t.learned.map(x => `${t.name}: ${x}`)), lost: input.ideas.length - tried.length }
