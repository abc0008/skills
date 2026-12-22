// Dry-runs every workflow against stubbed agents: node scripts/test_workflows.mjs
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'

const dir = join(dirname(fileURLToPath(import.meta.url)), '..', 'workflows')
const AsyncFunction = (async () => {}).constructor

function sample(schema) { // the smallest value that fits a schema
  const type = Array.isArray(schema.type) ? schema.type[0] : schema.type
  if (schema.enum) return schema.enum[0]
  if (type === 'object') return Object.fromEntries(Object.entries(schema.properties || {}).map(([k, v]) => [k, sample(v)]))
  return { array: [], string: 'x', number: 1, boolean: true }[type]
}
function checkSchema(s, where) {
  if (s.type === 'object') {
    for (const key of s.required || []) assert(s.properties[key], `${where}: required ${key} has no definition`)
    for (const [k, v] of Object.entries(s.properties || {})) checkSchema(v, `${where}.${k}`)
  }
  if (s.type === 'array') checkSchema(s.items, `${where}[]`)
}

async function run(name, args, reply = () => undefined) {
  const source = readFileSync(join(dir, name + '.js'), 'utf8')
  assert(source.startsWith('export const meta = {'), 'meta must come first')
  assert(!/Date\.now|Math\.random|new Date\(\)|\bimport\s*\(|require\(/.test(source), 'uses something the runtime forbids')
  const calls = [], phases = []
  const agent = async (prompt, opts = {}) => {
    assert(['fable', 'opus', 'sonnet'].includes(opts.model), `${opts.label}: no model named`)
    assert(['low', 'medium', 'high'].includes(opts.effort), `${opts.label}: no effort named`)
    assert(!/undefined|\[object Object\]/.test(prompt), `${opts.label}: broken prompt\n${prompt}`)
    checkSchema(opts.schema, opts.label)
    assert(JSON.stringify(opts.schema).length < 4096, `${opts.label}: schema too long`)
    calls.push({ prompt, ...opts })
    const r = reply(opts, prompt)
    return r === undefined ? sample(opts.schema) : r === null ? null : { ...sample(opts.schema), ...r }
  }
  const pipeline = (items, ...fns) => Promise.all(items.map(async item => {
    let v = item
    for (const fn of fns) v = await fn(v)
    return v
  }))
  const meta = {}
  const body = source.replace('export const meta =', 'Object.assign(meta,').replace(/\n}\n/, '\n})\n')
  const result = await new AsyncFunction('meta', 'args', 'agent', 'pipeline', 'phase', 'log', body)(
    meta, args, agent, pipeline, p => phases.push(p), () => {})
  assert.equal(meta.name, name)
  assert(phases.length >= 2, 'group the agents by phase')
  assert.doesNotThrow(() => JSON.stringify(result))
  return { result, calls }
}
const tests = {
  async 'plan: scouts on Sonnet, drafts on Opus, judged by Fable'() {
    const { calls } = await run('gated-plan', { goal: 'g' })
    assert.deepEqual(calls.map(c => c.model), [...Array(4).fill('sonnet'), ...Array(3).fill('opus'), 'fable'])
  },
  async 'plan: survives a lost scout and says so'() {
    const { result } = await run('gated-plan', { goal: 'g' }, o => o.label === 'scout 2' ? null : undefined)
    assert.equal(result.scouts_missing, 1)
  },
  async 'build: hard slices go to Opus, routine to Sonnet, in worktrees from the right commit'() {
    const slices = [{ id: 'a', task: 't', files: ['a'], check: 'c', level: 'hard' }, { id: 'b', task: 't', files: ['b'], check: 'c', level: 'routine' },
      { id: 'c', task: 't', files: ['c'], check: 'c', level: 'routine', after: ['a'] }]
    const { result, calls } = await run('gated-build', { goal: 'g', base: 'abc123', slices })
    assert.deepEqual(calls.slice(0, 2).map(c => c.model), ['opus', 'sonnet'])
    assert(calls.every(c => c.isolation === 'worktree' && c.prompt.includes('abc123')))
    assert.deepEqual(result.merge.map(m => m.id), ['a', 'b'])
    assert.deepEqual(result.not_started, ['c'])
  },
  async 'build: refuses two owners for one file'() {
    const s = id => ({ id, task: 't', files: ['same'], check: 'c', level: 'hard' })
    await assert.rejects(run('gated-build', { goal: 'g', base: 'x', slices: [s('a'), s('b')] }), /one owner/)
  },
  async 'build: a slice its confirmer rejects, or never confirms, is not merged'() {
    const s = id => ({ id, task: 't', files: [id], check: 'c', level: 'hard' })
    const { result } = await run('gated-build', { goal: 'g', base: 'x', slices: [s('a'), s('b'), s('d')] },
      o => o.label === 'confirm a' ? { holds: false, problems: ['loosened a test'] } : o.label === 'confirm b' ? null : undefined)
    assert.deepEqual(result.merge.map(m => m.id), ['d'])
    assert.deepEqual(result.redo.map(m => m.id), ['a', 'b'])
  },
  async 'climb: ranks on the second measurement, not the claim, and drops tampering'() {
    const ideas = ['liar', 'solid', 'cheat', 'nothing'].map(name => ({ name, idea: 'i' }))
    const again = { liar: [99, 98, 97], solid: [60, 61, 59], cheat: [1, 1, 1], nothing: [100, 100, 100] }
    const { result, calls } = await run('gated-climb', { goal: 'g', base: 'x', measure: 'm', better: 'lower', current: 100, noise: 5, ideas }, o => {
      if (again[o.label]) return { score: 10, commit: 'c-' + o.label }
      const n = o.label.replace('measure ', '')
      return { scores: again[n], tampered: n === 'cheat' }
    })
    assert.equal(result.winner.name, 'solid')
    assert.equal(result.winner.score, 60)
    assert.deepEqual(result.combine_next, ['solid'])
    assert.equal(calls.length, 8)
  },
  async 'climb: higher is better, and no winner is reported plainly'() {
    const ideas = [{ name: 'a', idea: 'i' }, { name: 'b', idea: 'i' }]
    const { result } = await run('gated-climb', { goal: 'g', base: 'x', measure: 'm', better: 'higher', current: 0.9, ideas },
      o => o.label.startsWith('measure') ? { scores: [0.8, 0.8, 0.8], tampered: false } : { score: 0.95, commit: 'c' })
    assert.equal(result.winner, null)
  },
  async 'review: disproved findings are labelled and Fable decides last'() {
    const finding = { severity: 'major', where: 'f:1', what: 'broken', repro: 'run it' }
    const { result, calls } = await run('gated-review', { brief: 'DECIDE EACH OF THESE\n- R1' }, o =>
      o.label === 'correctness' ? { findings: [finding, { ...finding, severity: 'minor' }] } : o.label === 'broken' ? { real: false } : undefined)
    assert.equal(result.disproved, 1)
    assert.equal(result.minor.length, 1)
    assert.equal(calls.at(-1).model, 'fable')
    assert(calls.at(-1).prompt.includes('"real":false'))
    assert(calls.every(c => (c.disallowedTools || []).includes('Edit')))
  },
  async 'every workflow explains missing input'() {
    for (const name of ['gated-plan', 'gated-build', 'gated-climb', 'gated-review']) await assert.rejects(run(name, undefined), /args/)
  },
}
let bad = 0
for (const [name, fn] of Object.entries(tests)) {
  try { await fn(); console.log('ok    ' + name) } catch (e) { bad++; console.log('FAIL  ' + name + '\n      ' + e.message) }
}
process.exit(bad ? 1 : 0)
