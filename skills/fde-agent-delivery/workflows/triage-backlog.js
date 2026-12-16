export const meta = {
  name: 'fde-triage-backlog',
  description: 'Triage a backlog of AI use cases against the agent-shaped and ready-to-build checks, then challenge every Build verdict and rank the survivors',
  phases: ['Load backlog', 'Score use cases', 'Challenge Build verdicts', 'Rank and write report'],
}

// TEMPLATE. Copy into the engagement folder and adapt before running.
// args: { rubricPath, backlogPath | useCases, contextPath?, outputPath?, limit? }
// See references/dynamic-workflows.md for the argument table.

const input = args || {}
if (!input.rubricPath) {
  throw new Error('args.rubricPath is required: the path to references/prioritize.md')
}
if (!input.useCases && !input.backlogPath) {
  throw new Error('Pass args.useCases (array) or args.backlogPath (file)')
}

const outputPath = input.outputPath || 'fde/triage/backlog-triage.md'
const context = input.contextPath
  ? `The organization's AI ambition and constraints are in ${input.contextPath}. Read it first.`
  : 'No organization context file was supplied. Do not assume one.'

const rating = { type: 'string', enum: ['yes', 'partial', 'no', 'unknown'] }
const readiness = { type: 'string', enum: ['in_place', 'dated', 'missing', 'unknown'] }
const route = { type: 'string', enum: ['build', 'delay', 'redirect', 'backlog'] }
const strings = { type: 'array', items: { type: 'string' } }

const useCaseListSchema = {
  type: 'object',
  required: ['useCases'],
  properties: {
    useCases: {
      type: 'array',
      items: {
        type: 'object',
        required: ['id', 'title', 'description'],
        properties: {
          id: { type: 'string' },
          title: { type: 'string' },
          description: { type: 'string' },
        },
      },
    },
  },
}

const scoreSchema = {
  type: 'object',
  required: ['id', 'title', 'steps', 'technical', 'commercial', 'readiness', 'route', 'rationale', 'unknowns', 'blockers'],
  properties: {
    id: { type: 'string' },
    title: { type: 'string' },
    steps: {
      type: 'array',
      items: {
        type: 'object',
        required: ['step', 'solution_type'],
        properties: {
          step: { type: 'string' },
          solution_type: {
            type: 'string',
            enum: ['agent', 'existing_product', 'ml_model', 'or_solver', 'plain_code', 'single_call', 'human'],
          },
        },
      },
    },
    technical: {
      type: 'object',
      required: ['orchestration', 'judgment', 'steerability', 'verifiable_output', 'definability'],
      properties: {
        orchestration: rating,
        judgment: rating,
        steerability: rating,
        verifiable_output: rating,
        definability: rating,
      },
    },
    commercial: {
      type: 'object',
      required: ['business_value', 'volume', 'error_tolerance', 'compensating_controls', 'durability'],
      properties: {
        business_value: rating,
        volume: rating,
        error_tolerance: rating,
        compensating_controls: rating,
        durability: rating,
      },
    },
    readiness: {
      type: 'object',
      required: ['systems', 'process_knowledge', 'data_access', 'people', 'security_compliance'],
      properties: {
        systems: readiness,
        process_knowledge: readiness,
        data_access: readiness,
        people: readiness,
        security_compliance: readiness,
      },
    },
    route,
    redirect_to: { type: 'string' },
    rationale: { type: 'string' },
    unknowns: strings,
    blockers: strings,
  },
}

const challengeSchema = {
  type: 'object',
  required: ['id', 'holds', 'revised_route', 'reason'],
  properties: {
    id: { type: 'string' },
    holds: { type: 'boolean' },
    revised_route: route,
    reason: { type: 'string' },
  },
}

const reportSchema = {
  type: 'object',
  required: ['reportPath', 'ranked_build_ids', 'summary'],
  properties: {
    reportPath: { type: 'string' },
    ranked_build_ids: strings,
    summary: { type: 'string' },
  },
}

phase('Load backlog')
let useCases = input.useCases
if (!useCases) {
  const loaded = await agent(
    `Read the use-case backlog at ${input.backlogPath} and return every use case in it. ` +
      'Give each a short stable id (keep an existing id if the file has one), a title, and a description ' +
      'that carries everything the file says about it. Do not merge, drop, or reword entries. Do not modify any file.',
    { schema: useCaseListSchema, label: 'load backlog' },
  )
  if (!loaded) throw new Error('The backlog loader did not return a result')
  useCases = loaded.useCases
}
if (input.limit) useCases = useCases.slice(0, input.limit)
log(`${useCases.length} use cases to triage`)

phase('Score use cases')
const scored = (
  await pipeline(useCases, useCase =>
    agent(
      'You are triaging one AI use case the way a forward deployed engineer would. ' +
        `Read the rubric at ${input.rubricPath} and apply it exactly: split the process into steps and assign each a solution type, ` +
        'rate technical shape and commercial shape, rate readiness, then choose a route. ' +
        `${context}\n\n` +
        `Use case:\n${JSON.stringify(useCase, null, 2)}\n\n` +
        'Rate only from what the description and context say. Where they are silent, answer "unknown" and put the question in unknowns. ' +
        'Never resolve an unknown in the use case\'s favor. If the route is redirect, name the better solution type in redirect_to. ' +
        'Put in blockers whatever has to change before a build could start. Do not modify any file.',
      { schema: scoreSchema, label: useCase.id },
    ),
  )
).filter(Boolean)
log(`${scored.length} of ${useCases.length} scored`)

phase('Challenge Build verdicts')
const builds = scored.filter(result => result.route === 'build')
const challenges = (
  await pipeline(builds, result =>
    agent(
      'Another reviewer routed this AI use case to Build, meaning a dedicated team should start now. ' +
        'Your job is to find the strongest reason that verdict is wrong: a cheaper solution type that covers the core of the work, ' +
        'a readiness item counted as in place without evidence, an error the process cannot absorb with no control named, ' +
        'or a commercial case that fails once cost per case is counted. ' +
        `The rubric is at ${input.rubricPath}. ${context}\n\n` +
        `Their verdict:\n${JSON.stringify(result, null, 2)}\n\n` +
        'Set holds to true only if you looked for such a reason and did not find one. Otherwise set holds to false, ' +
        'give the route it should have, and explain in reason. Do not modify any file.',
      { schema: challengeSchema, label: `challenge ${result.id}` },
    ),
  )
).filter(Boolean)

const overturned = {}
for (const challenge of challenges) {
  if (!challenge.holds) overturned[challenge.id] = challenge
}
const results = scored.map(result => {
  const challenge = overturned[result.id]
  if (!challenge) return result
  return {
    ...result,
    // A challenger that overturns Build but offers no other route means "not yet".
    route: challenge.revised_route === 'build' ? 'delay' : challenge.revised_route,
    original_route: 'build',
    challenge_reason: challenge.reason,
  }
})

const counts = { build: 0, delay: 0, redirect: 0, backlog: 0 }
for (const result of results) counts[result.route] += 1
log(`Routes after challenge: ${JSON.stringify(counts)}`)

phase('Rank and write report')
const report = await agent(
  `Write a backlog triage report to ${outputPath} from the results below.\n\n` +
    'Structure: (1) a one-paragraph headline with the route counts; (2) Build candidates in priority order; ' +
    '(3) Delay, each with what must change and a suggested owner role; (4) Redirect, each with the solution type to use instead; ' +
    '(5) Backlog, each with a revisit trigger; (6) open questions by use case; (7) day-one actions for the top Build candidates ' +
    '(access requests, environment, security review, SME time).\n\n' +
    'Rank the Build candidates by comparing them in pairs (which would you staff first given value, readiness, and error tolerance) ' +
    'and not by adding up ratings. Where a Build verdict was overturned, show the original route and the reason. ' +
    'State plainly that ratings marked unknown are unanswered questions, not passes.\n\n' +
    `Results:\n${JSON.stringify(results, null, 2)}`,
  { schema: reportSchema, label: 'write report' },
)

return {
  reportPath: report ? report.reportPath : null,
  counts,
  ranked_build_ids: report ? report.ranked_build_ids : [],
  summary: report ? report.summary : 'The report writer failed; the raw results are returned instead.',
  unscored: useCases.length - scored.length,
  results: report ? undefined : results,
}
